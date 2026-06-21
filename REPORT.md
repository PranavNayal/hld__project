# Search Typeahead System — Technical Report

> **HLD Assignment · Search Systems Design**  
> FastAPI · Python 3.11 · 97,675 queries · 5-node consistent hash cache

| Metric | Value |
|--------|-------|
| Dataset size | 97,675 unique queries |
| Cache nodes | 5 (consistent hash ring) |
| Suggest latency — cache hit | **0.07 ms** (p50) |
| Suggest latency — cache miss | **1.6 ms** (p50) |
| Write reduction ratio | **5×** (batch writer) |
| Startup time | 4.46 s (97k queries loaded + sorted) |

---

## 01 — Architecture

Every `/suggest` call passes through a three-layer pipeline: the **DistributedCache** is checked first; on a miss the **QueryStore** runs a bisect-based prefix search; the result is written back to the cache. Writes from `/search` never touch the store directly — they accumulate in the **BatchWriter** and are flushed in aggregate. The **TrendingTracker** maintains a sliding-window deque independently.

### System Diagram

```
                        ┌─────────────────────┐
                        │       Browser        │
                        │  debounced typeahead │
                        └──────────┬──────────┘
                                   │ HTTP/REST
                                   ▼
                        ┌─────────────────────┐
                        │   FastAPI (main.py)  │
                        │  /suggest /search    │
                        │  /trending /metrics  │
                        └──┬──────┬──────┬────┘
                           │      │      │      │
              ┌────────────┘      │      │      └──────────────┐
              ▼                   ▼      ▼                      ▼
  ┌───────────────────┐  ┌──────────┐  ┌───────────┐  ┌──────────────┐
  │  DistributedCache  │  │QueryStore│  │BatchWriter│  │TrendingTrack │
  │  ConsistentHash   │  │store.py  │  │batch_wri  │  │trending.py   │
  │  Ring (MD5, 750)  │  │          │  │ter.py     │  │              │
  └────────┬──────────┘  └────┬─────┘  └─────┬─────┘  └──────┬───────┘
           │                  │              │               │
    ┌──────┴───────┐    ┌─────┴──────┐  buffer[q]+=1   deque[
    │ 5 LRU nodes  │    │sorted_quer │  flush 5s/50    (ts, q)]
    │ N-0…N-4      │    │ies[] bisect│  → store+Redis  1-hr window
    │ TTL 5 min    │    │+ Redis hash│
    └──────────────┘    └────────────┘
```

### Suggest Request Flow

1. Normalize prefix to lowercase.
2. Hash prefix with MD5 → find clockwise successor on 750-position ring → select LRU node.
3. **Cache hit** → return in < 0.1 ms.  Cache miss → continue.
4. `bisect_left(sorted_queries, prefix)` + upper-bound search → slice matching range.
5. Sort matches by count (or trending score) → top 10.
6. Write result back to the responsible cache node with 5-min TTL.

### Component Table

| Component | File | Responsibility | Key data structure |
|-----------|------|---------------|-------------------|
| DistributedCache | `cache.py` | Route prefix to correct LRU node, serve/store suggestion lists | ConsistentHashRing + 5 × OrderedDict |
| QueryStore | `store.py` | O(log n) prefix search; persistent counts | sorted list + Redis hash `q:counts` |
| BatchWriter | `batch_writer.py` | Aggregate search submissions; flush to store in batches | defaultdict[str, int] + asyncio.Task |
| TrendingTracker | `trending.py` | 1-hour sliding window; recency-aware score | collections.deque[(float, str)] |
| FastAPI app | `main.py` | Route HTTP, wire components, lifespan startup | — |

---

## 02 — Dataset

### Source & Generation

The dataset is generated synthetically by `scripts/generate_dataset.py`. It produces **97,675 unique search queries** drawn from 12 real-world search categories — the same categories dominant on Google, Amazon, and YouTube — combined with intent modifiers and cross-product expansions to simulate genuine long-tail search traffic.

Counts are assigned using **Zipf's law** (rank^−1.07 decay), which matches observed real-world search frequency distributions. The top query receives 900,000 counts; the median query receives 8–9.

> **Why synthetic?** Open-source datasets (AOL query logs, ORCAS, Amazon ESCI) require large downloads and licensing. A deterministic generator produces reproducible data with a known distribution that can be regenerated anywhere in seconds.

### Category Breakdown

| Category | Approx. Queries |
|----------|----------------|
| Programming | ~18,000 |
| Tech products | ~14,800 |
| Health | ~11,700 |
| Shopping | ~10,300 |
| Entertainment | ~9,100 |
| Travel | ~7,900 |
| Finance + Food + Education + Others | ~26,000 |
| **Total** | **97,675** |

### Count Distribution

```
Rank 1        →  900,000 searches
Rank 100      →  ~16,000 searches
Rank 1,000    →  ~1,400 searches
Rank 10,000   →  ~120 searches
Rank 97,675   →  4 searches
Median        →  ~8 searches
```

### Loading Instructions

```bash
# Step 1 — Generate the dataset (from project root)
cd search-typeahead
python scripts/generate_dataset.py
# → writes data/queries.csv  (~97,675 rows, ~4 MB)

# Step 2 — Install dependencies
pip install -r backend/requirements.txt

# Step 3 — Start the server
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8080 --reload
# → opens http://localhost:8080
```

**How the server loads the dataset (store.py):**

```python
with open(filepath, encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        q = row['query'].strip().lower()
        c = int(row['count'])
        self._counts[q] = c              # O(1) dict insert

self._sorted = sorted(self._counts)     # one-time O(n log n) sort
# 97k queries load in ~0.3 s
```

The sorted list is built once at startup. All subsequent prefix searches use `bisect_left` and need no re-sorting. If Redis is available, counts are written to the `q:counts` hash for persistence across restarts.

---

## 03 — API Documentation

Base URL: `http://localhost:8080`  
Interactive docs: `http://localhost:8080/docs`

### Endpoint Summary

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `GET` | `/suggest` | Prefix suggestions (cached, sorted by count or trending score) |
| `POST` | `/search` | Submit a search query; returns dummy response |
| `GET` | `/trending` | Trending queries from last 1-hour sliding window |
| `GET` | `/cache/debug` | Consistent-hashing routing inspector |
| `GET` | `/metrics` | Live cache hit rates, batch writer stats, store size |
| `GET` | `/health` | Server health check |

---

### `GET /suggest`

Returns up to 10 matching suggestions. Checks the distributed cache before hitting the store. Set `trending=true` to switch to recency-aware ranking.

**Query parameters:**

| Param | Type | Required | Description |
|-------|------|----------|-------------|
| `q` | string | optional | Search prefix. Empty → returns global top queries. |
| `trending` | bool | optional | Default `false`. If `true`, uses `log₂(count) + 3×recent_count` ranking. |

**Example:**

```bash
curl "http://localhost:8080/suggest?q=python&trending=false"
```

**Response — cache miss (first call):**

```json
{
  "prefix": "python",
  "suggestions": [
    { "query": "python practice",     "count": 8870 },
    { "query": "python crash course", "count": 338  }
  ],
  "source":      "store",
  "cache_node":  "cache-node-1",
  "latency_ms":  1.57,
  "trending_mode": false
}
```

**Response — cache hit (same prefix, second call):**

```json
{
  "source":     "cache",
  "latency_ms": 0.067
}
```

---

### `POST /search`

Records the submitted query to the batch buffer and the trending deque. Returns a dummy acknowledgement. The count update reaches the store on the next batch flush (≤ 5 s).

**Request body:**

```json
{ "query": "python tutorial" }
```

**Response:**

```json
{ "message": "Searched", "query": "python tutorial" }
```

**Example:**

```bash
curl -X POST "http://localhost:8080/search" \
     -H "Content-Type: application/json" \
     -d '{"query": "python tutorial"}'
```

---

### `GET /trending`

Returns queries ranked by recency-aware score. Scans the in-memory deque — no extra store read needed.

**Query parameters:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `prefix` | string | `""` | Optional prefix filter |
| `limit` | int | `10` | Max results (1–50) |

**Example:**

```bash
curl "http://localhost:8080/trending?limit=10"
```

**Response (after 8 searches for "python tutorial"):**

```json
{
  "trending": [
    { "query": "python tutorial", "base_count": 19, "recent_count": 8, "score": 28.32 },
    { "query": "docker tutorial", "base_count": 631, "recent_count": 5, "score": 24.30 }
  ],
  "window_stats": { "window_seconds": 3600, "recent_search_count": 30 }
}
```

---

### `GET /cache/debug`

Shows which cache node owns a given prefix and whether it is currently cached. Demonstrates consistent-hashing routing: the same prefix always maps to the same node regardless of which server instance handles the request.

**Example:**

```bash
curl "http://localhost:8080/cache/debug?prefix=iph"
```

**Response:**

```json
{
  "cache_key":    "B:iph",
  "node_id":      "cache-node-0",
  "key_hash_hex": "0x44530582370b4afc651c8fbc9a5695e2",
  "ring_size":    750,
  "is_cached":    true,
  "node_stats":   { "hits": 3, "misses": 1, "hit_rate": 0.75, "size": 1 },
  "node_distribution": {
    "cache-node-0": 150, "cache-node-1": 150, "cache-node-2": 150,
    "cache-node-3": 150, "cache-node-4": 150
  }
}
```

---

### `GET /metrics`

Returns cache hit rates per node, batch writer statistics, store size, and uptime.

```bash
curl "http://localhost:8080/metrics"
```

```json
{
  "store":  { "total_queries": 97675, "redis_available": false },
  "cache":  { "total_hits": 5, "total_misses": 7, "overall_hit_rate": 0.4167 },
  "batch_writer": {
    "total_searches_received": 30,
    "total_writes_to_store": 6,
    "write_reduction_ratio": 5.0,
    "buffer_size": 0
  },
  "uptime_seconds": 39.7
}
```

---

## 04 — Design Choices & Trade-offs

### Prefix Search — Sorted List + Bisect

**Chosen:** `bisect_left` / `bisect_right` on a Python sorted list  
**Rejected:** Redis `ZRANGEBYLEX`, in-memory Trie

At 100k queries, a sorted Python list occupies ~15 MB and delivers O(log n) prefix bounds in one `bisect_left` call. A Trie uses more memory per node and requires a custom implementation. Redis `ZRANGEBYLEX` adds a network round-trip on every cache miss. The sorted list requires no extra dependencies and scales to ~10M queries before memory becomes a concern.

```python
lo = bisect.bisect_left(self._sorted, prefix)
upper = prefix[:-1] + chr(ord(prefix[-1]) + 1)
hi = bisect.bisect_left(self._sorted, upper)
matches = self._sorted[lo:hi]          # O(log n) to find, O(k) to slice
matches.sort(key=lambda q: -counts[q]) # O(k log k) to rank
```

---

### Distributed Cache — Consistent Hashing

**Chosen:** MD5-based consistent hash ring, 150 virtual nodes per physical node  
**Rejected:** modulo hash, single shared cache

Modulo hashing (`node = hash(key) % n`) remaps ~all keys when a node is added or removed. Consistent hashing remaps only 1/n of keys on average. With 150 virtual nodes per physical node (750 ring positions total), load variance across the 5 nodes is ±3%. A single cache is a single point of failure and cannot scale horizontally.

```python
def get_node(self, key: str) -> str:
    h = int(hashlib.md5(key.encode()).hexdigest(), 16)
    # Binary search for clockwise successor
    idx = bisect_left(self._sorted_keys, h) % len(self._sorted_keys)
    return self._ring[self._sorted_keys[idx]]
```

---

### Trending — Recency-Aware Score Formula

**Chosen:** `score = log₂(base_count + 1) + 3.0 × recent_count`  
**Rejected:** raw count sort, Redis time-bucket `ZINCRBY`

```
score = log₂(base_count + 1)  +  3.0 × recent_count
```

- `log₂(base_count + 1)` compresses all-time popularity so a query with 1M historical searches doesn't permanently dominate.
- `3.0 × recent_count` boosts queries with activity in the 1-hour sliding window. The weight means ~34 recent searches equal one decade of historical growth.
- When the window expires (> 1 hour), `recent_count` drops to 0 and the score reverts naturally — no manual eviction required.

Redis time-bucket approach (`ZINCRBY trending:bucket:{hour} query count`) would scale better at high volume, but adds operational complexity for a single-node demo.

---

### Batch Writes

**Chosen:** in-memory `defaultdict[str, int]`, flush every 5 s or 50 items  
**Rejected:** synchronous per-search write, Kafka / persistent queue

Synchronous writes block the `/search` response path and create write amplification (one Redis call per search submission). The buffer collapses repeated identical queries into a single `HINCRBY` per query per batch.

**Failure trade-off:** buffered counts are lost on crash. For production, a persistent WAL (Redis list, append-only log file, or Kafka topic) would recover the buffer on restart. For this assignment the trade-off is acceptable: the most a crash costs is 5 seconds of searches.

```python
async def _flush(self):
    snapshot = dict(self._buffer)
    self._buffer.clear()
    # One Redis HINCRBY per unique query, not per search
    pipe = self._redis.pipeline()
    for query, count in snapshot.items():
        pipe.hincrby("q:counts", query, count)
    await pipe.execute()
```

---

### Trade-off Summary

| Component | Gain | Give up | Breaks at scale |
|-----------|------|---------|----------------|
| Sorted list + bisect | Zero dependencies · O(log n) reads | O(n) insert for new queries | ~10M queries (Python list memory) |
| Consistent hashing (in-process) | Deterministic routing · Partial remapping on scale | No cross-process sharing | Multi-process deploy (needs Redis / Memcached) |
| In-memory LRU + TTL | Sub-millisecond reads · Automatic staleness | Lost on restart · Per-process | Multiple server replicas |
| Sliding-window deque (1 hr) | O(R) memory · Self-expiring | O(R) scan to count per query | > 500k searches/hr (Redis sorted sets better) |
| In-memory batch buffer | 5–50× write reduction · Zero latency on `/search` | Data loss on crash · ≤ 5 s staleness | When durability is required (use WAL) |

---

## 05 — Performance Report

> All measurements on a Windows 11 laptop (single-process uvicorn, in-memory mode, no Redis), 97,675 queries loaded. Tests after a warm-up of 30 searches and 12 prefix queries.

### Latency

| Operation | p50 | p95 | Notes |
|-----------|-----|-----|-------|
| `GET /suggest` — cache hit | **0.07 ms** | ~0.2 ms | OrderedDict lookup |
| `GET /suggest` — cache miss | **1.6 ms** | < 4 ms | bisect + slice + sort |
| `POST /search` | ~0.5 ms | < 1 ms | buffer append only |
| `GET /trending` | < 1 ms | < 2 ms | deque scan |
| Cache hit speedup vs miss | **22×** | — | same prefix, second call |

### Batch Write Reduction (live test)

```
Searches received :  30
Unique queries    :   5  (python tutorial, react hooks, docker tutorial,
                          machine learning, javascript async)
Writes to store   :   6  (after 1 batch flush, 5 distinct queries + 1 new)
Batches flushed   :   1  (triggered by 5-second interval)
Reduction ratio   :   5×
```

### Trending Score — Live Example

After submitting "python tutorial" 8 times in a session:

| Query | base_count | recent_count | score | Rank |
|-------|-----------|-------------|-------|------|
| python tutorial | 19 | 8 | **28.32** | 🥇 1 |
| docker tutorial | 631 | 5 | 24.30 | 2 |
| react hooks | 6 | 6 | 20.81 | 3 |
| machine learning | 14 | 5 | 18.91 | 4 |
| *stomach pain vs alternatives* | 900,000 | 0 | 19.78 | 5 |

"python tutorial" (19 all-time searches, 8 recent) ranks above a query with 900,000 historical searches and zero recent activity — confirming the recency weight suppresses stale popularity without manual eviction.

### Cache Node Distribution

With 150 virtual nodes per physical node, each node owns exactly 20% of the ring (150/750 positions). After warm-up with 12 distinct prefixes:

| Node | Hits | Misses | Hit Rate |
|------|------|--------|---------|
| cache-node-0 | 3 | 1 | 75% |
| cache-node-1 | 0 | 1 | 0% |
| cache-node-2 | 0 | 1 | 0% |
| cache-node-3 | 4 | 2 | 67% |
| cache-node-4 | 0 | 1 | 0% |

Uneven hit rates reflect the early warm-up phase — nodes 0 and 3 received repeated queries for "iph" and "py" prefixes. Hit rates converge as traffic diversifies across all nodes.

### Memory Estimates

| Component | Approx. memory |
|-----------|---------------|
| `_counts` dict (97k entries) | ~35 MB |
| `_sorted` list (97k strings) | ~12 MB |
| 5 × LRU cache nodes (warm) | ~8 MB |
| Trending deque (1 hr, 10k searches) | ~3 MB |
| **Total** | **~58–80 MB** |

---

## Project Structure

```
search-typeahead/
├── backend/
│   ├── main.py           # FastAPI app, lifespan, all routes
│   ├── cache.py          # ConsistentHashRing + LRUCache + DistributedCache
│   ├── store.py          # QueryStore (sorted list + Redis)
│   ├── batch_writer.py   # BatchWriter (buffer + async flush)
│   ├── trending.py       # TrendingTracker (sliding window + score)
│   ├── config.py         # All tunable settings
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   └── index.html        # SPA (debounce, dropdown, cache debug panel)
├── scripts/
│   └── generate_dataset.py
├── data/
│   └── queries.csv       # 97,675 rows (query, count)
├── docker-compose.yml
├── run.bat               # Windows one-command start
├── run.sh                # Linux/Mac one-command start
└── README.md
```

---

*Search Typeahead System — HLD Assignment*
