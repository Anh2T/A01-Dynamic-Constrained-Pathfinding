# Khai báo và kiểm tra cấu hình cạnh cấm, cạnh đóng, chiều dài tối đa và các điểm trung gian bắt buộc
from dataclasses import dataclass, field
from math import isfinite
from typing import Hashable
import networkx as nx

EdgeId = tuple[Hashable, Hashable, Hashable]

# Chuẩn hóa danh sách cạnh về tập các bộ ba (u, v, key)
def _normalize_edge_ids(edges, field_name: str) -> frozenset[EdgeId]:
    normalized = set()

    for edge in edges:
        if not isinstance(edge, (tuple, list)) or len(edge) != 3:
            raise ValueError(f"M ỗi phần tử trong {field_name}phải có dạng (u, v, key)")

        edge_id = tuple(edge)

        try:
            hash(edge_id)
        except TypeError as exc:
            raise ValueError(f"Định danh cạnh trong {field_name} phải có thể băm") from exc

        normalized.add(edge_id)
    return frozenset(normalized)

# Cấu hình các ràng buộc áp dụng cho một lần tìm đường
@dataclass(frozen=True)
class RouteConstraints:
    max_length_m: float | None = None
    forbidden_edges: frozenset[EdgeId] = field(default_factory=frozenset)
    closed_edges: frozenset[EdgeId] = field(default_factory=frozenset)
    required_waypoints: tuple[Hashable, ...] = field(default_factory=tuple)

    def __post_init__(self):
        if self.max_length_m is not None:
            try:
                max_length = float(self.max_length_m)
            except (TypeError, ValueError) as exc:
                raise ValueError("Giới hạn chiều dài phải là một số hợp lệ") from exc

            if not isfinite(max_length) or max_length < 0:
                raise ValueError("Giới hạn chiều dài phải là số hữu hạn không âm")

            object.__setattr__(self, "max_length_m", max_length)

        object.__setattr__(self, "forbidden_edges", _normalize_edge_ids(self.forbidden_edges, "forbidden_edges"))
        object.__setattr__(self, "closed_edges", _normalize_edge_ids(self.closed_edges, "closed_edges"))
        object.__setattr__(self, "required_waypoints", tuple(self.required_waypoints))

    @property
    # Tập hợp cạnh bị cấm hoặc đang đóng trong lần tìm đường
    def blocked_edges(self) -> frozenset[EdgeId]:
        return self.forbidden_edges | self.closed_edges

    # Trả về True nếu cạnh không bị cấm và không bị đóng
    def is_edge_allowed(self, edge: EdgeId) -> bool:
        return edge not in self.forbidden_edges and edge not in self.closed_edges

# Kiểm tra các nút trung gian và định danh cạnh trong cấu hình
def validate_constraints(graph: nx.MultiDiGraph, constraints: RouteConstraints) -> None:
    if not isinstance(constraints, RouteConstraints):
        raise TypeError("constraints phải là một đối tượng RouteConstraints")

    for waypoint in constraints.required_waypoints:
        if waypoint not in graph:
            raise ValueError(f"Điểm trung gian {waypoint} không tồn tại trong đồ thị")

    for edge in constraints.blocked_edges:
        if not graph.has_edge(*edge):
            raise ValueError(f"Cạnh bị cấm/đóng {edge} không tồn tại trong đồ thị")