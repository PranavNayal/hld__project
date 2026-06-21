"""
Distributed in-memory cache with consistent hashing.

Topology: 5 logical cache nodes arranged on a hash ring.
Each node runs an LRU cache with TTL eviction.
A prefix query is always routed to the same node — so repeated
lookups for "iph" always go to (say) cache-node-2, giving high
hit-rates per node and predictable routing for debugging.
"""

import hashlib
import time
import logging
from collections import OrderedDict
from typing import Optional

logger = logging.getLogger(__name__)


class LRUCache:
    """LRU cache with per-entry TTL."""

    def __init__(self, max_size: int = 2000, ttl: int = 300):
        self.max_size = max_size
        self.ttl = ttl
        self._cache: OrderedDict[str, list] = OrderedDict()
        self._expires: dict[str, float] = {}
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Optional[list]:
        if key not in self._cache:
            self.misses += 1
            return None
        if time.time() > self._expires.get(key, float("inf")):
            self._cache.pop(key, None)
            self._expires.pop(key, None)
            self.misses += 1
            return None
        self._cache.move_to_end(key)
        self.hits += 1
        return self._cache[key]

    def set(self, key: str, value: list) -> None:
        if key in self._cache:
            self._cache.move_to_end(key)
        else:
            if len(self._cache) >= self.max_size:
                self._evict()
            self._cache[key] = value
        self._expires[key] = time.time() + self.ttl

    def invalidate(self, key: str) -> None:
        self._cache.pop(key, None)
        self._expires.pop(key, None)

    def _evict(self) -> None:
        now = time.time()
        expired = [k for k, t in self._expires.items() if t < now]
        for k in expired:
            self._cache.pop(k, None)
            self._expires.pop(k, None)
        if len(self._cache) >= self.max_size:
            oldest = next(iter(self._cache))
            self._cache.pop(oldest)
            self._expires.pop(oldest, None)

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return round(self.hits / total, 4) if total else 0.0

    def stats(self) -> dict:
        return {
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": self.hit_rate,
            "size": len(self._cache),
            "max_size": self.max_size,
        }


class ConsistentHashRing:
    """
    Hash ring mapping arbitrary string keys to a fixed set of nodes.

    Each physical node is represented by `virtual_nodes` positions on
    the ring so that load distributes more evenly as nodes are added/removed.
    """

    def __init__(self, nodes: list[str], virtual_nodes: int = 150):
        self.virtual_nodes = virtual_nodes
        self._ring: dict[int, str] = {}
        self._sorted_keys: list[int] = []
        self._physical_nodes = list(nodes)

        for node in nodes:
            self._add_node(node)
        logger.info(
            "Hash ring: %d physical nodes × %d virtual = %d positions",
            len(nodes), virtual_nodes, len(self._ring),
        )

    def _hash(self, key: str) -> int:
        return int(hashlib.md5(key.encode("utf-8")).hexdigest(), 16)

    def _add_node(self, node: str) -> None:
        for i in range(self.virtual_nodes):
            h = self._hash(f"{node}:vnode:{i}")
            self._ring[h] = node
            self._sorted_keys.append(h)
        self._sorted_keys.sort()

    def get_node(self, key: str) -> str:
        h = self._hash(key)
        # Binary search for clockwise successor on the ring
        lo, hi = 0, len(self._sorted_keys) - 1
        pos = 0
        while lo <= hi:
            mid = (lo + hi) // 2
            if self._sorted_keys[mid] < h:
                lo = mid + 1
            else:
                pos = mid
                hi = mid - 1
        # Wrap around
        idx = pos % len(self._sorted_keys)
        return self._ring[self._sorted_keys[idx]]

    def get_node_with_meta(self, key: str) -> dict:
        h = self._hash(key)
        node = self.get_node(key)
        # Count virtual positions per physical node
        distribution = {}
        for n in self._physical_nodes:
            distribution[n] = sum(1 for v in self._ring.values() if v == n)
        return {
            "node": node,
            "key_hash_int": h,
            "key_hash_hex": hex(h),
            "ring_size": len(self._ring),
            "distribution": distribution,
        }


class DistributedCache:
    """
    Routes cache operations to the correct node via consistent hashing.
    Each node is an independent LRU cache.
    """

    def __init__(
        self,
        node_count: int = 5,
        virtual_nodes: int = 150,
        max_size_per_node: int = 2000,
        ttl: int = 300,
    ):
        self._node_ids = [f"cache-node-{i}" for i in range(node_count)]
        self.ring = ConsistentHashRing(self._node_ids, virtual_nodes)
        self.nodes: dict[str, LRUCache] = {
            nid: LRUCache(max_size=max_size_per_node, ttl=ttl)
            for nid in self._node_ids
        }

    def get(self, prefix: str) -> Optional[list]:
        node_id = self.ring.get_node(prefix)
        return self.nodes[node_id].get(prefix)

    def set(self, prefix: str, suggestions: list) -> str:
        node_id = self.ring.get_node(prefix)
        self.nodes[node_id].set(prefix, suggestions)
        return node_id

    def invalidate(self, prefix: str) -> None:
        node_id = self.ring.get_node(prefix)
        self.nodes[node_id].invalidate(prefix)

    def invalidate_for_query(self, query: str) -> int:
        """Invalidate cache entries for every prefix of a query."""
        count = 0
        for i in range(1, len(query) + 1):
            self.invalidate(query[:i])
            count += 1
        return count

    def debug(self, prefix: str) -> dict:
        meta = self.ring.get_node_with_meta(prefix)
        node = self.nodes[meta["node"]]
        cached = node.get(prefix)
        # Re-register the miss that debug caused
        if cached is not None:
            node.hits += 1  # get() already counted; undo the double-miss
        return {
            "prefix": prefix,
            "node_id": meta["node"],
            "key_hash_hex": meta["key_hash_hex"],
            "ring_size": meta["ring_size"],
            "node_distribution": meta["distribution"],
            "is_cached": cached is not None,
            "cached_suggestions": cached,
            "node_stats": node.stats(),
        }

    def global_stats(self) -> dict:
        total_hits = sum(n.hits for n in self.nodes.values())
        total_misses = sum(n.misses for n in self.nodes.values())
        total = total_hits + total_misses
        return {
            "total_hits": total_hits,
            "total_misses": total_misses,
            "overall_hit_rate": round(total_hits / total, 4) if total else 0.0,
            "nodes": {nid: n.stats() for nid, n in self.nodes.items()},
        }
