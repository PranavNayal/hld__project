"""
Primary query-count data store.

In-memory sorted list enables O(log n) prefix lookup via bisect.
Redis (optional) provides persistence across restarts.
"""

import asyncio
import bisect
import csv
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)


class QueryStore:
    def __init__(self):
        self._counts: dict[str, int] = {}      # query → all-time count
        self._sorted: list[str] = []            # lexicographically sorted query list
        self._redis = None
        self._lock = asyncio.Lock()
        self.total_loaded = 0
        self.redis_available = False

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    async def connect_redis(self, redis_url: str) -> bool:
        try:
            import redis.asyncio as aioredis
            client = aioredis.from_url(redis_url, decode_responses=True, socket_timeout=2)
            await client.ping()
            self._redis = client
            self.redis_available = True
            logger.info("Connected to Redis at %s", redis_url)
            return True
        except Exception as exc:
            logger.warning("Redis unavailable (%s). Running in-memory only.", exc)
            return False

    async def load_dataset(self, filepath: str) -> int:
        if self.redis_available:
            existing = await self._redis.hlen("q:counts")
            if existing > 1000:
                logger.info("Redis has %d queries — loading into memory index.", existing)
                return await self._load_from_redis()

        if not os.path.exists(filepath):
            logger.warning("Dataset not found at %s", filepath)
            return 0

        logger.info("Loading dataset from %s …", filepath)
        batch: dict[str, int] = {}
        with open(filepath, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                q = row.get("query", "").strip().lower()
                if not q:
                    continue
                try:
                    c = int(float(row.get("count", 1)))
                except (ValueError, TypeError):
                    c = 1
                batch[q] = c

        self._counts.update(batch)
        self._sorted = sorted(self._counts)
        self.total_loaded = len(self._counts)
        logger.info("Loaded %d queries into memory.", self.total_loaded)

        if self.redis_available:
            await self._bulk_write_redis(batch)

        return self.total_loaded

    async def _load_from_redis(self) -> int:
        raw = await self._redis.hgetall("q:counts")
        self._counts = {k: int(v) for k, v in raw.items()}
        self._sorted = sorted(self._counts)
        self.total_loaded = len(self._counts)
        return self.total_loaded

    async def _bulk_write_redis(self, batch: dict[str, int]) -> None:
        if not self._redis or not batch:
            return
        pipe = self._redis.pipeline(transaction=False)
        chunk_size = 1000
        items = list(batch.items())
        for i in range(0, len(items), chunk_size):
            chunk = dict(items[i:i + chunk_size])
            pipe.hset("q:counts", mapping={k: v for k, v in chunk.items()})
            await pipe.execute()
            pipe = self._redis.pipeline(transaction=False)

    # ------------------------------------------------------------------
    # Reads
    # ------------------------------------------------------------------

    def prefix_search(self, prefix: str, limit: int = 100) -> list[tuple[str, int]]:
        """Return up to `limit` (query, count) pairs matching prefix, by count desc."""
        if not prefix:
            top = sorted(self._counts.items(), key=lambda x: -x[1])
            return top[:limit]

        p = prefix.lower()
        lo = bisect.bisect_left(self._sorted, p)

        # Upper bound: same prefix but with last char bumped
        if p:
            upper = p[:-1] + chr(ord(p[-1]) + 1)
        else:
            upper = "\x7f"
        hi = bisect.bisect_left(self._sorted, upper)

        matches = [(q, self._counts.get(q, 0)) for q in self._sorted[lo:hi]]
        matches.sort(key=lambda x: -x[1])
        return matches[:limit]

    def get_count(self, query: str) -> int:
        return self._counts.get(query.lower().strip(), 0)

    def top_queries(self, n: int = 50) -> list[tuple[str, int]]:
        return sorted(self._counts.items(), key=lambda x: -x[1])[:n]

    # ------------------------------------------------------------------
    # Writes
    # ------------------------------------------------------------------

    async def increment(self, query: str, amount: int = 1) -> int:
        """Increment count in memory (no Redis write — batch writer handles that)."""
        q = query.lower().strip()
        async with self._lock:
            old = self._counts.get(q, 0)
            self._counts[q] = old + amount
            if old == 0:
                bisect.insort(self._sorted, q)
            return self._counts[q]

    async def batch_increment(self, updates: dict[str, int]) -> int:
        """Apply accumulated counts from batch writer. Writes to Redis."""
        if not updates:
            return 0
        async with self._lock:
            for q, amt in updates.items():
                q = q.lower().strip()
                old = self._counts.get(q, 0)
                self._counts[q] = old + amt
                if old == 0:
                    bisect.insort(self._sorted, q)

        if self.redis_available:
            pipe = self._redis.pipeline(transaction=False)
            for q, amt in updates.items():
                pipe.hincrby("q:counts", q.lower().strip(), amt)
            await pipe.execute()

        return len(updates)

    @property
    def query_count(self) -> int:
        return len(self._counts)
