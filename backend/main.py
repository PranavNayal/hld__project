"""
Search Typeahead Backend — FastAPI application.

Endpoints
---------
GET  /suggest?q=<prefix>&trending=<bool>  — prefix suggestions
POST /search                               — submit a search query
GET  /trending                             — global trending queries
GET  /cache/debug?prefix=<prefix>          — cache routing debug info
GET  /metrics                              — system metrics
GET  /health                               — health check
"""

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import os

from config import config
from cache import DistributedCache
from store import QueryStore
from batch_writer import BatchWriter
from trending import TrendingTracker

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Global singletons (initialised in lifespan)
# ---------------------------------------------------------------------------
store = QueryStore()
cache = DistributedCache(
    node_count=config.cache_node_count,
    virtual_nodes=config.cache_virtual_nodes,
    max_size_per_node=config.cache_max_entries_per_node,
    ttl=config.cache_ttl_seconds,
)
batch_writer = BatchWriter(
    store=store,
    cache=cache,
    flush_interval=config.batch_flush_interval,
    max_size=config.batch_max_size,
)
trending_tracker = TrendingTracker(
    store=store,
    window_seconds=config.trending_window_seconds,
    recent_weight=config.trending_recent_weight,
    top_n=config.trending_top_n,
)

_startup_time: float = 0.0
_server_start: float = 0.0


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    global _startup_time, _server_start
    _server_start = time.time()
    t0 = _server_start

    await store.connect_redis(config.redis_url)
    await store.load_dataset(config.dataset_path)
    batch_writer.start()

    _startup_time = time.time() - t0
    logger.info("Startup complete in %.2fs — %d queries loaded.", _startup_time, store.query_count)

    yield

    await batch_writer.stop()
    logger.info("Shutdown complete.")


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(title="Search Typeahead API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend
_frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.isdir(_frontend_dir):
    app.mount("/static", StaticFiles(directory=_frontend_dir), name="static")


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class SearchRequest(BaseModel):
    query: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _build_suggestions(
    prefix: str,
    use_trending: bool,
    limit: int = 10,
) -> list[dict]:
    """Core logic: return ranked suggestion dicts for a prefix."""
    if use_trending:
        return trending_tracker.get_trending(prefix)[:limit]

    matches = store.prefix_search(prefix, limit=limit * 3)
    return [
        {"query": q, "count": c}
        for q, c in matches[:limit]
    ]


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/")
async def root():
    index = os.path.join(_frontend_dir, "index.html")
    if os.path.exists(index):
        return FileResponse(index)
    return {"message": "Search Typeahead API", "docs": "/docs"}


@app.get("/suggest")
async def suggest(
    q: str = Query(default="", description="Search prefix"),
    trending: bool = Query(default=False, description="Use recency-aware ranking"),
):
    """
    Return up to 10 suggestions for the given prefix.

    - trending=false  →  sort by all-time count (historical popularity)
    - trending=true   →  sort by recency-aware score (log(count) + weight*recent)
    """
    prefix = q.strip().lower()
    t0 = time.perf_counter()

    # 1. Cache lookup (cache key includes trending flag so results don't mix)
    cache_key = f"{'T' if trending else 'B'}:{prefix}"
    cached = cache.get(cache_key)
    if cached is not None:
        latency_ms = (time.perf_counter() - t0) * 1000
        return {
            "prefix": prefix,
            "suggestions": cached,
            "source": "cache",
            "latency_ms": round(latency_ms, 3),
            "trending_mode": trending,
        }

    # 2. Compute from store / trending tracker
    suggestions = _build_suggestions(prefix, use_trending=trending)

    # 3. Store in cache
    node_id = cache.set(cache_key, suggestions)

    latency_ms = (time.perf_counter() - t0) * 1000
    return {
        "prefix": prefix,
        "suggestions": suggestions,
        "source": "store",
        "cache_node": node_id,
        "latency_ms": round(latency_ms, 3),
        "trending_mode": trending,
    }


@app.post("/search")
async def search(body: SearchRequest):
    """
    Submit a search query.
    Records the query in the batch buffer and returns a dummy response.
    The count update is eventually flushed to the primary store.
    """
    q = body.query.strip()
    if not q:
        raise HTTPException(status_code=400, detail="query must not be empty")

    await batch_writer.add(q)
    trending_tracker.record(q)

    return {"message": "Searched", "query": q}


@app.get("/trending")
async def trending_endpoint(
    prefix: str = Query(default="", description="Optional prefix filter"),
    limit: int = Query(default=10, ge=1, le=50),
):
    """Global trending queries, optionally filtered by prefix."""
    results = trending_tracker.get_trending(prefix)[:limit]
    return {
        "prefix": prefix or None,
        "trending": results,
        "window_stats": trending_tracker.window_stats(),
    }


@app.get("/cache/debug")
async def cache_debug(
    prefix: str = Query(default="", description="Prefix to debug"),
):
    """
    Show which cache node is responsible for this prefix and whether
    it is currently cached.  Demonstrates consistent-hashing routing.
    """
    key = f"B:{prefix.strip().lower()}"
    info = cache.debug(key)
    info["cache_key"] = key
    info["note"] = (
        "The same prefix always routes to the same node regardless of "
        "which server instance handles the request."
    )
    return info


@app.get("/metrics")
async def metrics():
    """System-wide metrics: cache hit rates, batch writer stats, store info."""
    return {
        "store": {
            "total_queries": store.query_count,
            "redis_available": store.redis_available,
        },
        "cache": cache.global_stats(),
        "batch_writer": batch_writer.stats(),
        "trending": trending_tracker.window_stats(),
        "startup_duration_seconds": round(_startup_time, 2),
        "uptime_seconds": round(time.time() - (_server_start or time.time()), 1),
    }


@app.get("/health")
async def health():
    return {"status": "ok", "queries_loaded": store.query_count}
