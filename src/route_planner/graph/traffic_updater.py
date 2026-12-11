# Quản lý trạng thái giao thông, thay đổi trọng số, giảm tốc độ, thay đổi cấu trúc, lịch sử cập nhật và khôi phục về đồ thị cơ sở
from copy import deepcopy
from math import isfinite
from typing import Hashable, Mapping
import networkx as nx
from config.settings import MAX_SPEED_KPH, REQUIRED_EDGE_ATTRIBUTES

EdgeId = tuple[Hashable, Hashable, Hashable]
_RESERVED_EDGE_ATTRIBUTES = {"length", "speed_kph", "travel_time"}

# Chuyển giá trị thành số thực hữu hạn lớn hơn 0
def _positive_finite(value, description: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{description} phải là một giá trị số") from exc

    if not isfinite(number) or number <= 0:
        raise ValueError(f"{description} phải là số hữu hạn lớn hơn 0")

    return number

# Kiểm tra định dạng định danh cạnh (u, v, key)
def _normalize_edge_id(edge: tuple) -> EdgeId:
    if not isinstance(edge, (tuple, list)) or len(edge) != 3:
        raise ValueError("Định danh cạnh phải có dạng (u, v, key)")

    normalized = tuple(edge)

    try:
        hash(normalized)
    except TypeError as exc:
        raise ValueError("Các thành phần của định danh cạnh phải có thể băm") from exc

    return normalized


"""Một trạng thái mạng giao thông độc lập được tạo từ đồ thị cơ sở.

    Đồ thị cơ sở luôn được giữ nguyên. Mọi thay đổi chỉ tác động lên bản sao
    đang hoạt động của kịch bản hiện tại.
"""
class TrafficNetworkState:
    def __init__(
        self,
        base_graph: nx.MultiDiGraph,
        scenario_name: str = "Kịch bản giao thông",
    ) -> None:
        if not isinstance(base_graph, nx.MultiDiGraph):
            raise TypeError("Đồ thị cơ sở phải là MultiDiGraph")

        if base_graph.number_of_nodes() == 0 or base_graph.number_of_edges() == 0:
            raise ValueError("Đồ thị cơ sở phải có cả nút và cạnh")

        self._validate_base_graph(base_graph)

        self._base_graph = deepcopy(base_graph)
        self._graph = deepcopy(base_graph)
        self._removed_edges: dict[EdgeId, dict] = {}
        self._change_log: list[dict] = []
        self._scenario_name = str(scenario_name).strip() or "Kịch bản giao thông"

    # Kiểm tra dữ liệu cạnh một lần khi khởi tạo trạng thái
    @staticmethod
    def _validate_base_graph(graph: nx.MultiDiGraph) -> None:
        required = set(REQUIRED_EDGE_ATTRIBUTES)
        for u, v, key, attributes in graph.edges(keys=True, data=True):
            missing = [name for name in required if name not in attributes]
            if missing:
                raise ValueError(f"Cạnh ({u}, {v}, {key}) thiếu thuộc tính: {missing}")

            _positive_finite(attributes.get("length"), "Chiều dài cạnh")
            _positive_finite(attributes.get("speed_kph"), "Tốc độ cạnh")
            _positive_finite(attributes.get("travel_time"), "Thời gian di chuyển")

    # Đồ thị đang hoạt động của kịch bản; chỉ truyền cho thuật toán đọc
    @property
    def graph(self) -> nx.MultiDiGraph:
        return self._graph

    
    @property
    def base_graph(self) -> nx.MultiDiGraph:
        # Trả về bản sao đồ thị gốc, tránh để bên ngoài sửa dữ liệu nền
        return deepcopy(self._base_graph)

    @property
    def scenario_name(self) -> str:
        return self._scenario_name

    # Các cạnh đang bị loại khỏi đồ thị hoạt động và có thể khôi phục
    @property
    def closed_edges(self) -> frozenset[EdgeId]:
        return frozenset(self._removed_edges)

    # Lịch sử cập nhật; trả về bản sao để tránh sửa lịch sử nội bộ
    @property
    def change_log(self) -> tuple[dict, ...]:
        return tuple(deepcopy(self._change_log))

    # Tạo bản sao độc lập của trạng thái giao thông hiện tại
    def snapshot(self) -> nx.MultiDiGraph:
        return deepcopy(self._graph)

    def _active_edge_attributes(self, edge: EdgeId) -> dict:
        edge = _normalize_edge_id(edge)
        u, v, key = edge

        if not self._graph.has_edge(u, v, key):
            if edge in self._removed_edges:
                raise ValueError(f"Cạnh {edge} đang đóng, cần mở lại trước khi cập nhật")
            raise ValueError(f"Cạnh {edge} không tồn tại trong đồ thị đang hoạt động")

        return self._graph[u][v][key]

    def _record_change(
        self,
        operation: str,
        edges: tuple[EdgeId, ...],
        before=None,
        after=None,
        details=None,
    ) -> None:
        self._change_log.append(
            {
                "operation": operation,
                "edges": tuple(edges),
                "before": deepcopy(before),
                "after": deepcopy(after),
                "details": deepcopy(details or {}),
            }
        )

    def increase_travel_time(self, edge: EdgeId, factor: float = 1.5,) -> None:
        """Tăng thời gian di chuyển trên một cạnh theo hệ số nhân.

        factor=1.5 nghĩa là thời gian mới bằng 150% thời gian hiện tại.
        Tốc độ hiệu dụng được cập nhật đồng bộ theo length/travel_time.
        """

        factor = _positive_finite(factor, "Hệ số tăng thời gian")
        if factor <= 1.0:
            raise ValueError("Hệ số tăng thời gian phải lớn hơn 1.")

        self._apply_travel_time_multipliers(
            {edge: factor},
            operation="Tăng thời gian di chuyển trên một cạnh",
        )

    def apply_travel_time_multipliers(self, edge_factors: Mapping[EdgeId, float],) -> None:
        """Thay đổi trọng số của nhiều cạnh theo các hệ số tăng thời gian.

        Tất cả dữ liệu được kiểm tra trước khi cập nhật để tránh cập nhật dở dang.
        Hệ số phải >= 1 vì phiên bản này mô phỏng ùn tắc/giảm chất lượng lưu thông.
        """

        self._apply_travel_time_multipliers(
            edge_factors,
            operation="Cập nhật thời gian di chuyển của nhiều cạnh",
        )

    def _apply_travel_time_multipliers(
        self,
        edge_factors: Mapping[EdgeId, float],
        operation: str,
    ) -> None:
        """Cài đặt nội bộ dùng chung cho cập nhật một hoặc nhiều cạnh."""

        if not isinstance(edge_factors, Mapping) or not edge_factors:
            raise ValueError("Phải cung cấp ít nhất một cạnh và hệ số cập nhật")

        prepared = []
        seen_edges = set()

        for raw_edge, raw_factor in edge_factors.items():
            edge = _normalize_edge_id(raw_edge)
            if edge in seen_edges:
                raise ValueError(f"Cạnh {edge} bị lặp trong yêu cầu cập nhật")
            seen_edges.add(edge)

            factor = _positive_finite(raw_factor, f"Hệ số của cạnh {edge}")
            if factor < 1.0:
                raise ValueError(
                    "Hệ số cập nhật thời gian phải lớn hơn hoặc bằng 1. "
                    "Muốn mô phỏng giảm tốc độ, hãy dùng reduce_speed()."
                )

            attributes = self._active_edge_attributes(edge)
            length = _positive_finite(attributes.get("length"), "Chiều dài cạnh")
            old_time = _positive_finite(attributes.get("travel_time"), "Thời gian di chuyển hiện tại")

            new_time = old_time * factor
            new_speed = length * 3.6 / new_time
            _positive_finite(new_speed, "Tốc độ hiệu dụng mới")

            prepared.append((edge, old_time, new_time, new_speed, factor))

        for edge, old_time, new_time, new_speed, factor in prepared:
            attributes = self._active_edge_attributes(edge)
            attributes["travel_time"] = new_time
            attributes["speed_kph"] = new_speed

        self._record_change(
            operation=operation,
            edges=tuple(item[0] for item in prepared),
            before={item[0]: item[1] for item in prepared},
            after={item[0]: item[2] for item in prepared},
            details={"he_so": {item[0]: item[4] for item in prepared}},
        )

    def reduce_speed(self, edge: EdgeId, new_speed_kph: float,) -> None:
        """Giảm tốc độ trên một cạnh và tính lại travel_time từ length."""

        edge = _normalize_edge_id(edge)
        attributes = self._active_edge_attributes(edge)

        old_speed = _positive_finite(attributes.get("speed_kph"), "Tốc độ hiện tại")
        old_time = _positive_finite(attributes.get("travel_time"), "Thời gian hiện tại")
        length = _positive_finite(attributes.get("length"), "Chiều dài cạnh")
        new_speed = _positive_finite(new_speed_kph, "Tốc độ mới")

        if new_speed >= old_speed:
            raise ValueError(
                f"Tốc độ mới ({new_speed:.2f} km/h) phải nhỏ hơn "
                f"tốc độ hiện tại ({old_speed:.2f} km/h)"
            )

        new_time = _positive_finite(length / (new_speed / 3.6), "Thời gian di chuyển mới")
        attributes["speed_kph"] = new_speed
        attributes["travel_time"] = new_time

        self._record_change(
            operation="Giảm tốc độ một cạnh",
            edges=(edge,),
            before={"speed_kph": old_speed, "travel_time": old_time},
            after={"speed_kph": new_speed, "travel_time": new_time},
        )

    # Loại một cạnh khỏi đồ thị đang hoạt động và lưu dữ liệu để mở lại
    def close_edge(self, edge: EdgeId) -> None:
        self.close_edges((edge,))

    # Đóng nhiều cạnh theo cách nguyên tử, giữ lại thuộc tính để khôi phục
    def close_edges(self, edges) -> None:
        normalized = tuple(_normalize_edge_id(edge) for edge in edges)
        if not normalized:
            raise ValueError("Danh sách cạnh cần đóng không được rỗng.")
        if len(set(normalized)) != len(normalized):
            raise ValueError("Danh sách cạnh cần đóng chứa định danh bị lặp.")

        # Xác thực toàn bộ trước khi thay đổi cấu trúc đồ thị.
        before = {}
        for edge in normalized:
            attributes = self._active_edge_attributes(edge)
            before[edge] = deepcopy(attributes)

        for edge in normalized:
            u, v, key = edge
            self._graph.remove_edge(u, v, key)
            self._removed_edges[edge] = before[edge]

        self._record_change(
            operation="Đóng cạnh và loại khỏi đồ thị đang hoạt động",
            edges=normalized,
            before=before,
        )

    # Thêm lại chính xác cạnh đã đóng, bao gồm khóa và thuộc tính ban đầu
    def reopen_edge(self, edge: EdgeId) -> None:
        self.reopen_edges((edge,))

    # Mở lại nhiều cạnh; chỉ khôi phục những cạnh đã được lưu khi đóng
    def reopen_edges(self, edges) -> None:
        normalized = tuple(_normalize_edge_id(edge) for edge in edges)
        if not normalized:
            raise ValueError("Danh sách cạnh cần mở lại không được rỗng")
        if len(set(normalized)) != len(normalized):
            raise ValueError("Danh sách cạnh cần mở lại chứa định danh bị lặp")

        for edge in normalized:
            if edge not in self._removed_edges:
                raise ValueError(f"Không có dữ liệu đã lưu để mở lại cạnh {edge}.")
            if self._graph.has_edge(*edge):
                raise ValueError(f"Cạnh {edge} đã tồn tại trong đồ thị đang hoạt động")

        restored_attributes = {}
        for edge in normalized:
            u, v, key = edge
            attributes = deepcopy(self._removed_edges[edge])
            self._graph.add_edge(u, v, key=key, **attributes)
            restored_attributes[edge] = attributes

        for edge in normalized:
            del self._removed_edges[edge]

        self._record_change(
            operation="Mở lại cạnh và thêm vào đồ thị đang hoạt động",
            edges=normalized,
            after=restored_attributes,
        )

    def add_edge(
        self,
        u: Hashable,
        v: Hashable,
        key: Hashable,
        length_m: float,
        speed_kph: float,
        extra_attributes: Mapping | None = None,
    ) -> EdgeId:
        """Thêm một cạnh mới vào trạng thái hiện tại.

        travel_time được tính theo công thức length / (speed_kph / 3.6).
        Hai nút đầu/cuối phải tồn tại; tốc độ mới không vượt MAX_SPEED_KPH để
        giữ điều kiện an toàn cho heuristic A* hiện tại của dự án.
        """

        if u not in self._graph or v not in self._graph:
            raise ValueError("Hai nút đầu/cuối phải tồn tại trong đồ thị")

        try:
            hash(key)
        except TypeError as exc:
            raise ValueError("Khóa cạnh phải có thể băm") from exc

        edge = (u, v, key)
        if self._graph.has_edge(u, v, key) or edge in self._removed_edges:
            raise ValueError(f"Cạnh {edge} đã tồn tại hoặc đang được lưu để mở lại")

        length = _positive_finite(length_m, "Chiều dài cạnh mới")
        speed = _positive_finite(speed_kph, "Tốc độ cạnh mới")
        maximum_speed = _positive_finite(MAX_SPEED_KPH, "Tốc độ tối đa cấu hình")

        if speed > maximum_speed:
            raise ValueError(f"Tốc độ cạnh mới không được vượt {maximum_speed:.2f} km/h")

        attributes = deepcopy(dict(extra_attributes or {}))
        conflicting = _RESERVED_EDGE_ATTRIBUTES.intersection(attributes)
        if conflicting:
            raise ValueError("Không truyền các thuộc tính length, speed_kph, travel_time trong extra_attributes; hãy dùng tham số chuyên biệt")

        travel_time = _positive_finite(length / (speed / 3.6), "Thời gian cạnh mới")
        attributes.update(
            {
                "length": length,
                "speed_kph": speed,
                "travel_time": travel_time,
            }
        )

        self._graph.add_edge(u, v, key=key, **attributes)
        self._record_change(
            operation="Thêm cạnh mới vào đồ thị đang hoạt động",
            edges=(edge,),
            after={edge: attributes},
        )

        return edge

    # Khôi phục hoàn toàn trạng thái về đồ thị cơ sở
    def reset(self) -> None:
        self._graph = deepcopy(self._base_graph)
        self._removed_edges.clear()
        self._change_log.clear()

    # Trả về thông tin tóm tắt trạng thái hiện tại
    def summary(self) -> dict:
        return {
            "scenario_name": self._scenario_name,
            "node_count": self._graph.number_of_nodes(),
            "active_edge_count": self._graph.number_of_edges(),
            "closed_edge_count": len(self._removed_edges),
            "change_count": len(self._change_log),
        }
