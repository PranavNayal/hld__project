"""
Trending search tracker.

Approach
--------
We maintain a deque of (timestamp, query) tuples representing every
search submitted during the session.  When a trending score is needed
we count, for each query, how many times it appears in the last
`window_seconds` (default 1 hour).

Trending score formula
----------------------
    score = log2(base_count + 1) + recent_weight * recent_count

- log2(base_count + 1)  — compresses the all-time count so a query
  with 1 M historical searches doesn't permanently dominate over a
  query that just went viral.
- recent_weight * recent_count  — boosts queries with activity in the
  sliding window.  The weight (default 3) makes ~34 recent searches
  worth as much as 10× the historical count boost.

Staleness prevention
--------------------
Entries older than `window_seconds` are lazily pruned on every call
to `get_trending`, so a flash-trending query naturally drops off after
its window expires without any extra bookkeeping.

Trade-offs
----------
- Memory: O(R) where R = searches in the last hour. At 10k searches/hr
  that is ~300 KB — acceptable.
- Latency: O(R) scan to count per-query frequencies, then O(k log k)
  sort. For this assignment scale (~10k searches/hr) this is fast.
  At higher scale a Redis sorted-set approach (one ZINCRBY per search,
  TTL via a rolling time-bucket key) would be more efficient.
"""

import math
import time
import logging
from collections import deque, defaultdict

logger = logging.getLogger(__name__)


class TrendingTracker:
    def __init__(
        self,
        store,
        window_seconds: int = 3600,
        recent_weight: float = 3.0,
        top_n: int = 20,
    ):
        self._store = store
        self._window = window_seconds
        self._weight = recent_weight
        self._top_n = top_n
        self._recent: deque[tuple[float, str]] = deque()   # (ts, query)

    def record(self, query: str) -> None:
        self._recent.append((time.time(), query.lower().strip()))

    def _prune(self) -> None:
        cutoff = time.time() - self._window
        while self._recent and self._recent[0][0] < cutoff:
            self._recent.popleft()

    def get_trending(self, prefix: str = "") -> list[dict]:
        """
        Return top-n trending queries (optionally filtered by prefix).
        Each item: {"query": str, "base_count": int, "recent_count": int, "score": float}
        """
        self._prune()

        # Count recent hits per query
        recent_counts: dict[str, int] = defaultdict(int)
        for _, q in self._recent:
            if not prefix or q.startswith(prefix.lower()):
                recent_counts[q] += 1

        # If no recent activity for the prefix, fall back to historical top-n
        if not recent_counts and prefix:
            matches = self._store.prefix_search(prefix, limit=self._top_n)
            return [
                {
                    "query": q,
                    "base_count": c,
                    "recent_count": 0,
                    "score": round(math.log2(c + 1), 4),
                }
                for q, c in matches[:self._top_n]
            ]

        # Combine historical + recent for all candidate queries
        candidates = set(recent_counts.keys())
        if not prefix:
            # Also add global top queries so the trending list isn't empty at startup
            for q, _ in self._store.top_queries(50):
                candidates.add(q)

        scored = []
        for q in candidates:
            if prefix and not q.startswith(prefix.lower()):
                continue
            base = self._store.get_count(q)
            recent = recent_counts.get(q, 0)
            score = math.log2(base + 1) + self._weight * recent
            scored.append(
                {
                    "query": q,
                    "base_count": base,
                    "recent_count": recent,
                    "score": round(score, 4),
                }
            )

        scored.sort(key=lambda x: -x["score"])
        return scored[:self._top_n]

    def window_stats(self) -> dict:
        self._prune()
        return {
            "window_seconds": self._window,
            "recent_search_count": len(self._recent),
            "recent_weight": self._weight,
        }
