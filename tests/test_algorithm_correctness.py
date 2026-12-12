from math import isclose
import networkx as nx
from src.route_planner.algorithms.a_star import a_star
from src.route_planner.algorithms.dijkstra import dijkstra
from src.route_planner.algorithms.route_constraints import RouteConstraints


def ensure(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


# Tạo hai tuyến: tuyến qua A dài thời gian hơn tuyến qua B
def build_regression_graph() -> nx.MultiDiGraph:
    graph = nx.MultiDiGraph()
    # Tọa độ mô phỏng tại khu vực Nha Trang (x = kinh độ, y = vĩ độ).
    graph.add_node("S", x=109.0, y=12.0)
    graph.add_node("A", x=109.09, y=12.0)
    graph.add_node("B", x=109.001, y=12.0)
    graph.add_node("T", x=109.1, y=12.0)

    speed_kph = 60.0

    def add_road_edge(source, target, length_m: float) -> None:
        travel_time_s = length_m / (speed_kph / 3.6)
        graph.add_edge(
            source,
            target,
            key=0,
            length=length_m,
            speed_kph=speed_kph,
            travel_time=travel_time_s,
        )

    # Tuyến qua A: 10.500 + 1.200 = 11.700 m, tương ứng 702 giây.
    add_road_edge("S", "A", 10_500.0)
    add_road_edge("A", "T", 1_200.0)

    # Tuyến qua B: 120 + 11.020 = 11.140 m, tương ứng 668,4 giây.
    add_road_edge("S", "B", 120.0)
    add_road_edge("B", "T", 11_020.0)

    return graph


def check_unconstrained_optimality(graph: nx.MultiDiGraph) -> None:
    print("\n========== KIỂM TRA A* CƠ BẢN ==========")

    dijkstra_result = dijkstra(graph, "S", "T")
    a_star_result = a_star(graph, "S", "T")

    ensure(dijkstra_result.found, "Dijkstra không tìm được tuyến thử nghiệm.")
    ensure(a_star_result.found, "A* không tìm được tuyến thử nghiệm.")
    ensure(
        isclose(
            dijkstra_result.total_time_s,
            668.4,
            rel_tol=1e-9,
            abs_tol=1e-6,
        ),
        "Chi phí tuyến tối ưu của đồ thị thử nghiệm không đúng như thiết kế.",
    )
    ensure(
        isclose(
            dijkstra_result.total_time_s,
            a_star_result.total_time_s,
            rel_tol=1e-9,
            abs_tol=1e-6,
        ),
        "A* trả về tuyến có thời gian lớn hơn Dijkstra.",
    )
    ensure(
        a_star_result.node_path == ["S", "B", "T"],
        "A* không chọn tuyến tối ưu đi qua nút B.",
    )

    print("Dijkstra tìm được tuyến tối ưu: Đạt.")
    print("A* trả về cùng chi phí tối ưu: Đạt.")
    print("A* chọn đúng tuyến S -> B -> T: Đạt.")
    print(f"Tổng thời gian tối ưu: {a_star_result.total_time_s:.2f} giây")


def check_constrained_optimality(graph: nx.MultiDiGraph) -> None:
    print("\n========== KIỂM TRA A* CÓ RÀNG BUỘC ==========")

    constraints = RouteConstraints(
        max_length_m=12_000.0,
        required_waypoints=("B",),
    )

    dijkstra_result = dijkstra(
        graph,
        "S",
        "T",
        constraints=constraints,
    )
    a_star_result = a_star(
        graph,
        "S",
        "T",
        constraints=constraints,
    )

    ensure(
        dijkstra_result.found and a_star_result.found,
        "Một trong hai thuật toán không tìm được tuyến thỏa ràng buộc.",
    )
    ensure(
        "B" in dijkstra_result.node_path and "B" in a_star_result.node_path,
        "Tuyến đường không đi qua điểm trung gian bắt buộc B.",
    )
    ensure(
        dijkstra_result.total_distance_m <= constraints.max_length_m
        and a_star_result.total_distance_m <= constraints.max_length_m,
        "Tuyến đường vượt giới hạn chiều dài.",
    )
    ensure(
        isclose(
            dijkstra_result.total_time_s,
            a_star_result.total_time_s,
            rel_tol=1e-9,
            abs_tol=1e-6,
        ),
        "A* có ràng buộc trả về chi phí khác Dijkstra.",
    )

    print("Dijkstra tìm được tuyến đáp ứng ràng buộc: Đạt.")
    print("A* tìm được tuyến đáp ứng ràng buộc: Đạt.")
    print("Hai thuật toán có cùng chi phí: Đạt.")


def check_same_source_and_target(graph: nx.MultiDiGraph) -> None:
    print("\n========== KIỂM TRA ĐIỂM ĐẦU TRÙNG ĐIỂM CUỐI ==========")

    for algorithm_name, algorithm in (("Dijkstra", dijkstra), ("A*", a_star)):
        result = algorithm(graph, "S", "S")
        ensure(result.found, f"{algorithm_name} không xử lý được source = target.")
        ensure(result.node_path == ["S"], f"Đường đi của {algorithm_name} không đúng.")
        ensure(result.edge_path == [], f"{algorithm_name} trả về cạnh khi source = target.")
        ensure(result.total_time_s == 0.0, f"Thời gian của {algorithm_name} phải bằng 0.")
        ensure(result.total_distance_m == 0.0, f"Chiều dài của {algorithm_name} phải bằng 0.")
        print(f"{algorithm_name} xử lý source = target: Đạt.")


def main() -> None:
    print("========== KIỂM THỬ TÍNH ĐÚNG ĐẮN THUẬT TOÁN ==========")

    graph = build_regression_graph()
    check_unconstrained_optimality(graph)
    check_constrained_optimality(graph)
    check_same_source_and_target(graph)

    print("\nHoàn thành kiểm thử tính đúng đắn thuật toán.")


if __name__ == "__main__":
    main()
