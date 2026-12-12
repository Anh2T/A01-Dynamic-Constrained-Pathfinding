# Định nghĩa cấu trúc kết quả chung
from dataclasses import dataclass, field
from typing import Hashable

@dataclass
class RouteResult:
    algorithm: str
    source: Hashable
    target: Hashable

    found: bool = False

    node_path: list = field(default_factory=list)
    edge_path: list = field(default_factory=list)

    total_time_s: float | None = None
    total_distance_m: float | None = None

    expanded_nodes: int = 0
    expanded_labels: int = 0
    runtime_ms: float = 0.0
    failure_reason: str | None = None
