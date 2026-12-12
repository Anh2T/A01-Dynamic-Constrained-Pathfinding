# Kiểm tra đầu vào, chọn cạnh phù hợp giữa các cạnh song song, truy vết và tổng hợp kết quả
from math import asin, cos, isfinite, radians, sin, sqrt
from collections.abc import Iterable
from typing import Hashable
import networkx as nx
from config.settings import ROUTE_WEIGHT_ATTRIBUTE, MAX_SPEED_KPH
from .route_result import RouteResult

EARTH_RADIUS_M = 6_371_000.0
_MAX_SPEED_CACHE_KEY = "_route_planner_max_speed_mps"

# Kiểm tra đồ thị và hai nút đầu/cuối trước khi tìm đường
def validate_search_request(graph: nx.MultiDiGraph, source: Hashable, target: Hashable) -> None:
    
    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError("Đồ thị đầu vào phải là MultiDiGraph.")

    if graph.number_of_nodes() == 0:
        raise ValueError("Đồ thị không có nút nào.")

    if source not in graph:
        raise ValueError(f"Nút xuất phát {source} không tồn tại trong đồ thị.")

    if target not in graph:
        raise ValueError(f"Nút đích {target} không tồn tại trong đồ thị.")

# Chuyển một giá trị thành số thực hữu hạn lớn hơn 0
def _positive_number(value, description: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{description} không phải giá trị số hợp lệ.")

    if not isfinite(number) or number <= 0:
        raise ValueError(f"{description} phải là số hữu hạn lớn hơn 0.")

    return number

# Lấy và kiểm tra thời gian, chiều dài của một cạnh (u, v, key)
def get_edge_metrics(graph: nx.MultiDiGraph, edge: tuple) -> tuple[float, float]:
    u, v, edge_key = edge

    if not graph.has_edge(u, v, edge_key):
        raise ValueError(f"Cạnh ({u}, {v}, {edge_key}) không tồn tại trong đồ thị")
    
    attributes = graph[u][v][edge_key]
    edge_time = _positive_number(attributes.get(ROUTE_WEIGHT_ATTRIBUTE), f"Thời gian cạnh ({u}, {v}, {edge_key})")
    edge_length = _positive_number(attributes.get("length"), f"Chiều dài cạnh ({u}, {v}, {edge_key})")

    return edge_time, edge_length

# Chọn cạnh có thời gian di chuyển nhỏ nhất giữa hai nút u và v
def select_best_parallel_edge(graph: nx.MultiDiGraph, u: Hashable, v: Hashable) -> tuple:
    parallel_edges = graph.get_edge_data(u, v)
    if not parallel_edges:
        raise ValueError(f"Không tìm thấy cạnh từ nút {u} đến nút {v}.")

    candidates = []
    for edge_key, attributes in parallel_edges.items():
        edge_time = _positive_number(attributes.get(ROUTE_WEIGHT_ATTRIBUTE), f"Thời gian cạnh ({u}, {v}, {edge_key})")
        edge_length = _positive_number(attributes.get("length"), f"Chiều dài cạnh ({u}, {v}, {edge_key})")
        candidates.append((edge_key, attributes, edge_time, edge_length))

    best_edge = min(candidates, key=lambda item: (item[2], item[3], repr(item[0])))

    return best_edge[0], best_edge[1], best_edge [2]

# Tính tốc độ cạnh lớn nhất (m/s) để heuristic A* không đánh giá quá cao
def maximum_speed_mps(graph: nx.MultiDiGraph) -> float:
    configured_speed_mps = _positive_number(
        float(MAX_SPEED_KPH) / 3.6,
        "MAX_SPEED_KPH sau khi đổi sang m/s",
    )

    cached_speed = graph.graph.get(_MAX_SPEED_CACHE_KEY)
    if cached_speed is not None:
        return max(
            configured_speed_mps,
            _positive_number(cached_speed, "Tốc độ tối đa đã lưu cho heuristic"),
        )

    observed_max_speed_mps = 0.0
    for u, v, edge_key in graph.edges(keys=True):
        edge_time, edge_length = get_edge_metrics(graph, (u, v, edge_key))
        observed_max_speed_mps = max(observed_max_speed_mps, edge_length / edge_time,)

    safe_speed_mps = max(configured_speed_mps, observed_max_speed_mps)
    graph.graph[_MAX_SPEED_CACHE_KEY] = safe_speed_mps
    return safe_speed_mps

def _node_coordinates(graph: nx.MultiDiGraph, node: Hashable) -> tuple[float, float]:

    if node not in graph:
        raise ValueError(f"Nút {node} không tồn tại trong đồ thị.")

    attributes = graph.nodes[node]
    if "x" not in attributes or "y" not in attributes:
        raise ValueError(f"Nút {node} thiếu tọa độ GPS x hoặc y.")

    try:
        longitude = float(attributes["x"])
        latitude = float(attributes["y"])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Tọa độ GPS của nút {node} không hợp lệ.") from exc

    if not isfinite(latitude) or not isfinite(longitude):
        raise ValueError(f"Tọa độ GPS của nút {node} không hữu hạn.")
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError(f"Tọa độ GPS của nút {node} nằm ngoài phạm vi hợp lệ.")

    return latitude, longitude

# Ước lượng cận dưới thời gian qua các điểm dừng theo đúng thứ tự
def estimate_remaining_time_seconds(graph: nx.MultiDiGraph, current_node: Hashable, stop_nodes: Iterable[Hashable], max_speed_mps: float,) -> float:
    safe_speed = _positive_number(max_speed_mps, "Tốc độ tối đa dùng cho heuristic")
    stops = tuple(stop_nodes)
    curr_latitude, curr_longitude = _node_coordinates(graph, current_node)

    total_distance_m = 0.0
    for stop in stops:
        stop_latitude, stop_longitude = _node_coordinates(graph, stop)
        total_distance_m += haversine_distance_m(
            curr_latitude,
            curr_longitude,
            stop_latitude,
            stop_longitude,
        )
        curr_latitude = stop_latitude
        curr_longitude = stop_longitude

    return total_distance_m / safe_speed

# Truy vết đường đi từ nút đích về nút xuất phát
def reconstruct_path(source: Hashable, target: Hashable, predecessors: dict) -> tuple[list, list]:
    if source == target:
        return [source], []

    if target not in predecessors:
        return [], []

    node_path = [target]
    edge_path = []

    current = target
    while current != source:
        if current not in predecessors:
            return [], []

        previous_node, edge_key = predecessors[current]
        edge_path.append((previous_node, current, edge_key))
        current = previous_node
        node_path.append(current)

    node_path.reverse()
    edge_path.reverse()
    return node_path, edge_path

# Tạo kết quả thống nhất và tính tổng thời gian, chiều dài tuyến đường
def build_route_result(graph: nx.MultiDiGraph, algorithm: str, source: Hashable, target: Hashable, node_path: list, edge_path: list, expanded_nodes: int, runtime_ms: float,expanded_labels: int | None = None) -> RouteResult:
    found = bool(node_path)

    if found:
        if len(node_path) != len(edge_path) + 1:
            raise ValueError("Số nút và số cạnh trong đường đi không khớp")

        total_time_s = 0.0
        total_distance_m = 0.0

        for edge in edge_path:
            edge_time, edge_length = get_edge_metrics(graph, edge)
            total_time_s += edge_time
            total_distance_m += edge_length
        
    else:
        total_time_s = None
        total_distance_m = None

    return RouteResult(
        algorithm=algorithm,
        source=source,
        target=target,
        found=found,
        node_path=node_path,
        edge_path=edge_path,
        total_time_s=total_time_s,
        total_distance_m=total_distance_m,
        expanded_nodes=expanded_nodes,
        expanded_labels=(expanded_nodes if expanded_labels is None else expanded_labels),
        runtime_ms=runtime_ms
    )

# Tính khoảng cách đường chim bay giữa hai tọa độ GPS, đơn vị mét
def haversine_distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1 = radians(float(lat1))
    lon1 = radians(float(lon1))
    lat2 = radians(float(lat2))
    lon2 = radians(float(lon2))

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = sin(delta_lat/2)**2 + cos(lat1)*cos(lat2)*sin(delta_lon/2)**2
    a = min(1.0, max(0.0, a))
    return 2 * EARTH_RADIUS_M * asin(sqrt(a))