# Điều phối kiểm thử, gọi hai thuật toán trên cùng một đồ thị và đối chiếu kết quả
from math import isclose
from itertools import combinations

import networkx as nx

from config.paths import PROCESSED_GRAPH_FILE
from src.route_planner.graph.osm_loader import load_graph

from src.route_planner.algorithms.dijkstra import dijkstra
from src.route_planner.algorithms.a_star import a_star

from src.route_planner.algorithms.common import haversine_distance_m

from config.settings import ROUTE_WEIGHT_ATTRIBUTE


def select_test_nodes(graph: nx.MultiDiGraph) -> tuple:
    """
    Chọn cặp nút cách xa nhau nhất trong thành phần liên thông mạnh lớn nhất.

    Hai nút trong cùng thành phần liên thông mạnh có đường đi có hướng
    từ nút này đến nút kia.
    """

    components = list(nx.strongly_connected_components(graph))

    if not components:
        raise ValueError("Đồ thị không có thành phần liên thông mạnh.")

    largest_component = max(components, key=len)

    if len(largest_component) < 2:
        raise ValueError(
            "Không đủ nút để lựa chọn điểm đầu và điểm cuối kiểm thử."
        )

    nodes = sorted(largest_component, key=str)

    best_source = None
    best_target = None
    max_distance = -1.0

    for source, target in combinations(nodes, 2):

        source_data = graph.nodes[source]
        target_data = graph.nodes[target]

        distance = haversine_distance_m(
            float(source_data["y"]),
            float(source_data["x"]),
            float(target_data["y"]),
            float(target_data["x"])
        )

        if distance > max_distance:
            max_distance = distance
            best_source = source
            best_target = target

    return best_source, best_target


def verify_route_result(
    graph: nx.MultiDiGraph,
    result
) -> tuple[bool, str]:
    """
    Kiểm tra độc lập đường đi và tổng thời gian, chiều dài trả về.
    """

    if not result.found:
        return False, "Thuật toán không tìm được đường đi."

    if len(result.node_path) != len(result.edge_path) + 1:
        return False, "Số nút và số cạnh không khớp."

    total_time = 0.0
    total_distance = 0.0

    for index, (u, v, edge_key) in enumerate(result.edge_path):

        if result.node_path[index] != u:
            return False, "Thứ tự nút trong đường đi không hợp lệ."

        if result.node_path[index + 1] != v:
            return False, "Cặp nút của cạnh không khớp đường đi."

        if not graph.has_edge(u, v, edge_key):
            return False, f"Cạnh ({u}, {v}, {edge_key}) không tồn tại."

        attributes = graph[u][v][edge_key]

        total_time += float(
            attributes[ROUTE_WEIGHT_ATTRIBUTE]
        )

        total_distance += float(
            attributes["length"]
        )

    time_valid = isclose(
        total_time,
        result.total_time_s,
        rel_tol=1e-9,
        abs_tol=1e-6
    )

    distance_valid = isclose(
        total_distance,
        result.total_distance_m,
        rel_tol=1e-9,
        abs_tol=1e-6
    )

    if not time_valid:
        return False, "Tổng thời gian trả về không chính xác."

    if not distance_valid:
        return False, "Tổng chiều dài trả về không chính xác."

    return True, "Đường đi và các thông số đều hợp lệ."


def display_result(graph, result):
    """
    Hiển thị kết quả của một thuật toán.
    """

    print(f"\n========== KẾT QUẢ {result.algorithm.upper()} ==========")

    print("Có tìm được đường đi:", "Có" if result.found else "Không")
    print("Nút xuất phát:", result.source)
    print("Nút đích:", result.target)

    if not result.found:
        print("Không tồn tại tuyến đường phù hợp.")
        return

    print("Số nút trên tuyến đường:", len(result.node_path))
    print("Số cạnh trên tuyến đường:", len(result.edge_path))

    print(
        f"Tổng thời gian: {result.total_time_s:.2f} giây "
        f"({result.total_time_s / 60:.2f} phút)"
    )

    print(
        f"Tổng chiều dài: {result.total_distance_m:.2f} mét "
        f"({result.total_distance_m / 1000:.3f} km)"
    )

    print("Số nút được mở rộng:", result.expanded_nodes)
    print(f"Thời gian thực thi: {result.runtime_ms:.3f} ms")

    if len(result.node_path) <= 20:
        print("Đường đi:", result.node_path)
    else:
        print("Một phần đường đi:")
        print("Đầu tuyến:", result.node_path[:10])
        print("Cuối tuyến:", result.node_path[-5:])

    valid, message = verify_route_result(graph, result)

    print("Kiểm tra kết quả:", message)


def main():
    print("\n========== KIỂM THỬ THUẬT TOÁN TÌM ĐƯỜNG ==========")

    # Tải đồ thị
    graph = load_graph(PROCESSED_GRAPH_FILE)

    print("Đọc đồ thị giao thông thành công.")
    print("Số nút:", graph.number_of_nodes())
    print("Số cạnh:", graph.number_of_edges())

    # Chọn hai nút kiểm thử có khả năng đi đến nhau.
    source, target = select_test_nodes(graph)

    print("\n========== THÔNG TIN KIỂM THỬ ==========")
    print("Nút xuất phát:", source)
    print("Nút đích:", target)

    # Hai thuật toán sử dụng chung đồ thị và cùng điểm đầu/cuối.
    dijkstra_result = dijkstra(
        graph,
        source,
        target
    )

    a_star_result = a_star(
        graph,
        source,
        target
    )

    # Hiển thị kết quả.
    display_result(graph, dijkstra_result)
    display_result(graph, a_star_result)

    print("\n========== SO SÁNH HAI THUẬT TOÁN ==========")

    if dijkstra_result.found and a_star_result.found:

        same_time = isclose(
            dijkstra_result.total_time_s,
            a_star_result.total_time_s,
            rel_tol=1e-9,
            abs_tol=1e-6
        )

        if same_time:
            print("Hai thuật toán tìm được tổng thời gian bằng nhau.")
        else:
            print("CẢNH BÁO: Tổng thời gian của hai thuật toán khác nhau.")

        print(
            "Số nút được mở rộng bởi Dijkstra:",
            dijkstra_result.expanded_nodes
        )

        print(
            "Số nút được mở rộng bởi A*:",
            a_star_result.expanded_nodes
        )

        print(
            f"Thời gian Dijkstra: {dijkstra_result.runtime_ms:.3f} ms"
        )

        print(
            f"Thời gian A*: {a_star_result.runtime_ms:.3f} ms"
        )

    else:
        print("Không thể so sánh vì ít nhất một thuật toán không tìm được đường.")

    print("\nHoàn thành kiểm thử hai thuật toán.")


if __name__ == "__main__":
    main()
