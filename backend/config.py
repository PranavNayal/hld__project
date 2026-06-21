import os
from dataclasses import dataclass, field


@dataclass
class Config:
    # Redis
    redis_url: str = field(default_factory=lambda: os.getenv("REDIS_URL", "redis://localhost:6379"))

    # Distributed cache
    cache_node_count: int = 5
    cache_virtual_nodes: int = 150   # replicas per node on the ring
    cache_ttl_seconds: int = 300     # 5-minute TTL per entry
    cache_max_entries_per_node: int = 2000

    # Batch writer
    batch_flush_interval: float = 5.0   # seconds between flushes
    batch_max_size: int = 50            # flush early if buffer reaches this

    # Trending
    trending_window_seconds: int = 3600  # 1-hour sliding window
    trending_recent_weight: float = 3.0  # multiplier applied to recent count
    trending_top_n: int = 20

    # Suggestions
    max_suggestions: int = 10

    # Dataset
    dataset_path: str = field(
        default_factory=lambda: os.path.join(
            os.path.dirname(__file__), "..", "data", "queries.csv"
        )
    )

    # Server
    host: str = "0.0.0.0"
    port: int = 8000


config = Config()
