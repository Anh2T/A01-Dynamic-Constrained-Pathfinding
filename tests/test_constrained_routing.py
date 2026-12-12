from math import isclose

from config.paths import PROCESSED_GRAPH_FILE
from src.route_planner.graph.osm_loader import load_graph
from src.route_planner.algorithms.dijkstra import dijkstra
from src.route_planner.algorithms.a_star import a_star
from src.route_planner.algorithms.route_constraints import RouteConstraints
from tests.test_routing import select_test_nodes, verify_route_result


def verify_constraints(graph, result, constraints):
    """Kiểm tra kết quả có đáp ứng cấu hình ràng buộc hay không."""

    if not result.found:
        return False, result.failure_reason or "Không tìm thấy đường đi."

    valid, message = verify_route_result(graph, result)
    if not valid:
        return False, message

    blocked_edges = constraints.blocked_edges
    if any(edge in blocked_edges for edge in result.edge_path):
        return False, "Tuyến đường chứa cạnh bị cấm hoặc đang đóng."

    if (
        constraints.max_length_m is not None
        and result.total_distance_m > constraints.max_length_m + 1e-6
    ):
        return False, "Tuyến đường vượt giới hạn chiều dài."

    current_waypoint_index = 0
    for node in result.node_path:
        if (
            current_waypoint_index < len(constraints.required_waypoints)
            and node == constraints.required_waypoints[current_waypoint_index]
        ):
            current_waypoint_index += 1

    if current_waypoint_index != len(constraints.required_waypoints):
        return False, "Tuyến đường không đi qua đầy đủ điểm trung gian theo thứ tự."

    return True, "Đường đi và tất cả ràng buộc đều hợp lệ."


def display_constrained_result(graph, result, constraints):
    """Hiển thị kết quả và xác minh các ràng buộc."""

    print(f"\n========== KẾT QUẢ {result.algorithm.upper()} ==========")
    print("Có tìm được đường đi:", "Có" if result.found else "Không")

    if not result.found:
        print("Lý do:", result.failure_reason)
        print("Số nút vật lý được mở rộng:", result.expanded_nodes)
        print("Số nhãn/trạng thái được mở rộng:", result.expanded_labels)
        print(f"Thời gian thực thi: {result.runtime_ms:.3f} ms")
        return False

    print("Số nút trên tuyến đường:", len(result.node_path))
    print("Số cạnh trên tuyến đường:", len(result.edge_path))
    print(f"Tổng thời gian: {result.total_time_s:.2f} giây")
    print(f"Tổng chiều dài: {result.total_distance_m:.2f} mét")
    print("Số nút vật lý được mở rộng:", result.expanded_nodes)
    print("Số nhãn/trạng thái được mở rộng:", result.expanded_labels)
    print(f"Thời gian thực thi: {result.runtime_ms:.3f} ms")

    valid, message = verify_constraints(graph, result, constraints)
    print("Kiểm tra ràng buộc:", message)
    return valid


def main():
    print("\n========== KIỂM THỬ TÌM ĐƯỜNG CÓ RÀNG BUỘC ==========")

    # Tải đồ thị đúng một lần và dùng chung cho tất cả tình huống.
    graph = load_graph(PROCESSED_GRAPH_FILE)
    print("Đọc đồ thị giao thông thành công.")
    print("Số nút:", graph.number_of_nodes())
    print("Số cạnh:", graph.number_of_edges())

    source, target = select_test_nodes(graph)
    print("Nút xuất phát:", source)
    print("Nút đích:", target)

    # Tạo tuyến đường cơ sở để lấy waypoint và các cạnh dùng làm tình huống kiểm thử.
    baseline = dijkstra(graph, source, target)
    if not baseline.found or len(baseline.edge_path) < 3:
        raise RuntimeError(
            "Không tìm được tuyến đường cơ sở đủ dài để tạo tình huống kiểm thử."
        )

    waypoint = baseline.node_path[len(baseline.node_path) // 2]
    forbidden_edge = baseline.edge_path[len(baseline.edge_path) // 3]
    closed_edge = baseline.edge_path[(2 * len(baseline.edge_path)) // 3]

    constraints = RouteConstraints(
        max_length_m=baseline.total_distance_m * 1.5,
        forbidden_edges={forbidden_edge},
        closed_edges={closed_edge},
        required_waypoints=(waypoint,)
    )

    print("\n========== CẤU HÌNH RÀNG BUỘC ==========")
    print("Cạnh bị cấm:", forbidden_edge)
    print("Cạnh đang đóng:", closed_edge)
    print("Điểm trung gian bắt buộc:", waypoint)
    print(f"Chiều dài tối đa: {constraints.max_length_m:.2f} mét")

    dijkstra_result = dijkstra(
        graph, source, target, constraints=constraints
    )
    a_star_result = a_star(
        graph, source, target, constraints=constraints
    )

    dijkstra_valid = display_constrained_result(
        graph, dijkstra_result, constraints
    )
    a_star_valid = display_constrained_result(
        graph, a_star_result, constraints
    )

    print("\n========== SO SÁNH HAI THUẬT TOÁN CÓ RÀNG BUỘC ==========")

    if dijkstra_result.found and a_star_result.found:
        same_cost = isclose(
            dijkstra_result.total_time_s,
            a_star_result.total_time_s,
            rel_tol=1e-9,
            abs_tol=1e-6
        )
        print(
            "Tổng thời gian hai thuật toán bằng nhau:",
            "Có" if same_cost else "Không"
        )
        print("Dijkstra hợp lệ:", "Có" if dijkstra_valid else "Không")
        print("A* hợp lệ:", "Có" if a_star_valid else "Không")
    else:
        print("Ít nhất một thuật toán không tìm được đường thỏa mãn.")
        print("Dijkstra hợp lệ:", "Có" if dijkstra_valid else "Không")
        print("A* hợp lệ:", "Có" if a_star_valid else "Không")

    # Kiểm thử riêng trường hợp giới hạn chiều dài chắc chắn không đủ.
    impossible_constraints = RouteConstraints(max_length_m=0.0)
    impossible_result = dijkstra(
        graph,
        source,
        target,
        constraints=impossible_constraints
    )

    print("\n========== KIỂM THỬ KHÔNG CÓ ĐƯỜNG THỎA MÃN ==========")
    print("Có tìm được đường đi:", "Có" if impossible_result.found else "Không")
    print("Lý do:", impossible_result.failure_reason)

    if impossible_result.found:
        raise AssertionError(
            "Thuật toán đã trả về đường đi dù giới hạn chiều dài bằng 0."
        )

    if dijkstra_result.found and a_star_result.found:
        if not (dijkstra_valid and a_star_valid):
            raise AssertionError("Kết quả tìm đường có ràng buộc chưa hợp lệ.")
        if not isclose(
            dijkstra_result.total_time_s,
            a_star_result.total_time_s,
            rel_tol=1e-9,
            abs_tol=1e-6
        ):
            raise AssertionError(
                "Dijkstra và A* có ràng buộc trả về chi phí khác nhau."
            )

    print("\nHoàn thành kiểm thử tìm đường có ràng buộc.")


if __name__ == "__main__":
    main()
