"""
Batch write buffer for search-count updates.

Instead of writing to the primary store on every search submission,
we accumulate counts in an in-memory dict and flush periodically.
This reduces store write pressure by collapsing N identical queries
into a single increment operation.

Failure trade-off: if the process crashes between flushes, the
buffered counts are lost.  For this assignment that is acceptable;
production systems would use a persistent WAL (e.g. Redis list or
an append-only log file) to recover the buffer on restart.
"""

import asyncio
import logging
import time
from collections import defaultdict

logger = logging.getLogger(__name__)


class BatchWriter:
    def __init__(self, store, cache, flush_interval: float = 5.0, max_size: int = 50):
        self._store = store
        self._cache = cache
        self._buffer: dict[str, int] = defaultdict(int)
        self._lock = asyncio.Lock()
        self._flush_interval = flush_interval
        self._max_size = max_size

        # Observability
        self.total_searches_received = 0
        self.total_writes_to_store = 0
        self.total_batches_flushed = 0
        self.last_flush_at: float = time.time()
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        self._task = asyncio.create_task(self._background_flush())
        logger.info(
            "BatchWriter started (interval=%.1fs, max_size=%d)",
            self._flush_interval, self._max_size,
        )

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
        await self._flush()

    async def add(self, query: str) -> None:
        q = query.lower().strip()
        async with self._lock:
            self._buffer[q] += 1
            self.total_searches_received += 1
            should_flush = len(self._buffer) >= self._max_size

        if should_flush:
            await self._flush()

    async def _flush(self) -> None:
        async with self._lock:
            if not self._buffer:
                return
            snapshot = dict(self._buffer)
            self._buffer.clear()

        written = await self._store.batch_increment(snapshot)
        self.total_writes_to_store += written
        self.total_batches_flushed += 1
        self.last_flush_at = time.time()

        # Invalidate cache for every affected query's prefixes
        for q in snapshot:
            self._cache.invalidate_for_query(q)

        logger.debug(
            "BatchWriter flushed: %d distinct queries, %d total searches in batch",
            len(snapshot), sum(snapshot.values()),
        )

    async def _background_flush(self) -> None:
        while True:
            await asyncio.sleep(self._flush_interval)
            await self._flush()

    def stats(self) -> dict:
        return {
            "buffer_size": len(self._buffer),
            "total_searches_received": self.total_searches_received,
            "total_writes_to_store": self.total_writes_to_store,
            "total_batches_flushed": self.total_batches_flushed,
            "write_reduction_ratio": round(
                self.total_searches_received / max(self.total_writes_to_store, 1), 2
            ),
            "seconds_since_last_flush": round(time.time() - self.last_flush_at, 1),
        }
