"""Kiểm thử tích hợp dịch vụ tìm đường của dự án A01.

Phạm vi:
- 3.7.3: Kiểm thử dịch vụ trên mạng giao thông biến động.
- 3.7.4: Kiểm thử lựa chọn thuật toán và ràng buộc.
- 3.7.5: Kiểm thử không có đường đi và đầu vào không hợp lệ.

Chạy từ thư mục gốc dự án:
    python -m tests.test_route_service
"""

from math import isclose

import networkx as nx

from config.paths import PROCESSED_GRAPH_FILE
from src.route_planner.graph.osm_loader import load_graph
from src.route_planner.graph.traffic_updater import TrafficNetworkState
from src.route_planner.algorithms.route_constraints import RouteConstraints
from src.route_planner.services.route_service import find_route
from tests.test_routing import select_test_nodes, verify_route_result


def ensure(condition: bool, message: str) -> None:
    """Dừng kiểm thử ngay khi điều kiện không đạt."""

    if not condition:
        raise AssertionError(message)


def expect_exception(case_name: str, expected_exception, action) -> None:
    """Xác nhận thao tác phát sinh đúng loại ngoại lệ mong đợi."""

    try:
        action()
    except expected_exception:
        print(f"{case_name}: Đạt.")
    except Exception as error:
        raise AssertionError(
            f"{case_name}: Phát sinh sai loại ngoại lệ "
            f"({type(error).__name__})."
        ) from error
    else:
        raise AssertionError(
            f"{case_name}: Không phát sinh ngoại lệ như mong đợi."
        )


def verify_found_route(graph: nx.MultiDiGraph, result, case_name: str) -> None:
    """Dùng lại bộ xác minh tuyến đường chung của dự án."""

    ensure(result.found, f"{case_name}: Không tìm được đường đi.")

    valid, message = verify_route_result(graph, result)
    ensure(valid, f"{case_name}: Tuyến đường không hợp lệ. {message}")


def check_algorithm_selection(
    graph: nx.MultiDiGraph,
    source,
    target,
) -> None:
    """Kiểm tra dịch vụ chuẩn hóa tên và lựa chọn đúng thuật toán."""

    print("\n========== 3.7.4 - KIỂM TRA LỰA CHỌN THUẬT TOÁN ==========")

    dijkstra_result = find_route(
        graph=graph,
        source=source,
        target=target,
        algorithm="  Dijkstra  ",
    )
    a_star_result = find_route(
        graph=graph,
        source=source,
        target=target,
        algorithm="  A*  ",
    )

    verify_found_route(graph, dijkstra_result, "Dijkstra qua dịch vụ")
    verify_found_route(graph, a_star_result, "A* qua dịch vụ")

    ensure(
        dijkstra_result.algorithm == "Dijkstra",
        "Dịch vụ không trả về đúng tên thuật toán Dijkstra.",
    )
    ensure(
        a_star_result.algorithm == "A*",
        "Dịch vụ không trả về đúng tên thuật toán A*.",
    )
    ensure(
        isclose(
            dijkstra_result.total_time_s,
            a_star_result.total_time_s,
            rel_tol=1e-9,
            abs_tol=1e-6,
        ),
        "Dijkstra và A* không cho cùng tổng thời gian trên cùng đồ thị.",
    )

    print("Lựa chọn Dijkstra: Đạt.")
    print("Lựa chọn A*: Đạt.")
    print("Chuẩn hóa khoảng trắng trong tên thuật toán: Đạt.")
    print("Hai thuật toán có cùng tổng thời gian: Đạt.")


def check_constraint_dispatch(
    graph: nx.MultiDiGraph,
    source,
    target,
    baseline_result,
) -> None:
    """Kiểm tra dịch vụ truyền ràng buộc đến cả Dijkstra và A*."""

    print("\n========== 3.7.4 - KIỂM TRA ĐIỀU PHỐI RÀNG BUỘC ==========")

    ensure(
        len(baseline_result.node_path) >= 3,
        "Tuyến cơ sở quá ngắn để chọn một điểm trung gian riêng biệt.",
    )

    middle_index = len(baseline_result.node_path) // 2
    waypoint = baseline_result.node_path[middle_index]

    constraints = RouteConstraints(
        max_length_m=baseline_result.total_distance_m * 1.5,
        required_waypoints=(waypoint,),
    )

    dijkstra_result = find_route(
        graph=graph,
        source=source,
        target=target,
        algorithm="dijkstra",
        constraints=constraints,
    )
    a_star_result = find_route(
        graph=graph,
        source=source,
        target=target,
        algorithm="astar",
        constraints=constraints,
    )

    verify_found_route(graph, dijkstra_result, "Dijkstra có ràng buộc")
    verify_found_route(graph, a_star_result, "A* có ràng buộc")

    ensure(
        waypoint in dijkstra_result.node_path,
        "Dijkstra không đi qua điểm trung gian bắt buộc.",
    )
    ensure(
        waypoint in a_star_result.node_path,
        "A* không đi qua điểm trung gian bắt buộc.",
    )

    ensure(
        dijkstra_result.total_distance_m <= constraints.max_length_m + 1e-6,
        "Dijkstra vượt giới hạn chiều dài.",
    )
    ensure(
        a_star_result.total_distance_m <= constraints.max_length_m + 1e-6,
        "A* vượt giới hạn chiều dài.",
    )

    ensure(
        isclose(
            dijkstra_result.total_time_s,
            a_star_result.total_time_s,
            rel_tol=1e-9,
            abs_tol=1e-6,
        ),
        "Dijkstra và A* có ràng buộc không cho cùng tổng thời gian.",
    )

    print("Dijkstra xử lý ràng buộc: Đạt.")
    print("A* xử lý ràng buộc: Đạt.")
    print("Đi qua điểm trung gian bắt buộc: Đạt.")
    print("Không vượt giới hạn chiều dài: Đạt.")
    print("Hai thuật toán có cùng tổng thời gian: Đạt.")


def check_unreachable_route(
    graph: nx.MultiDiGraph,
    source,
    target,
) -> None:
    """Tạo đồ thị thử nghiệm không thể đi đến đích."""

    print("\n========== 3.7.5 - KIỂM TRA KHÔNG CÓ ĐƯỜNG ĐI ==========")

    ensure(source != target, "Nút xuất phát và nút đích phải khác nhau.")

    # Chỉ sửa bản sao; không làm thay đổi đồ thị dùng cho các kiểm thử khác.
    disconnected_graph = graph.copy()
    incoming_edges = list(
        disconnected_graph.in_edges(target, keys=True)
    )
    disconnected_graph.remove_edges_from(incoming_edges)

    ensure(
        disconnected_graph.number_of_edges() < graph.number_of_edges(),
        "Không loại bỏ được cạnh đi vào nút đích để tạo tình huống thử.",
    )

    dijkstra_result = find_route(
        graph=disconnected_graph,
        source=source,
        target=target,
        algorithm="dijkstra",
    )
    a_star_result = find_route(
        graph=disconnected_graph,
        source=source,
        target=target,
        algorithm="astar",
    )

    ensure(
        not dijkstra_result.found,
        "Dijkstra phải thông báo không tìm thấy đường trong đồ thị thử nghiệm.",
    )
    ensure(
        not a_star_result.found,
        "A* phải thông báo không tìm thấy đường trong đồ thị thử nghiệm.",
    )
    ensure(
        dijkstra_result.failure_reason,
        "Dijkstra chưa cung cấp lý do không tìm được đường.",
    )
    ensure(
        a_star_result.failure_reason,
        "A* chưa cung cấp lý do không tìm được đường.",
    )

    print("Dijkstra xử lý trường hợp không có đường: Đạt.")
    print("A* xử lý trường hợp không có đường: Đạt.")
    print("Kết quả có lý do thất bại: Đạt.")


def check_no_feasible_constraint(
    graph: nx.MultiDiGraph,
    source,
    target,
) -> None:
    """Kiểm tra trường hợp có đồ thị nhưng không có tuyến thỏa ràng buộc."""

    print("\n========== 3.7.5 - KIỂM TRA KHÔNG THỎA RÀNG BUỘC ==========")

    # source và target khác nhau; giới hạn dương rất nhỏ không đủ cho hành trình.
    impossible_constraints = RouteConstraints(max_length_m=1e-6)

    result = find_route(
        graph=graph,
        source=source,
        target=target,
        algorithm="astar",
        constraints=impossible_constraints,
    )

    ensure(
        not result.found,
        "Thuật toán trả về tuyến đường vượt giới hạn chiều dài cho phép.",
    )
    ensure(
        result.failure_reason,
        "Kết quả không có lý do khi không tìm được tuyến thỏa ràng buộc.",
    )

    print("Không trả về tuyến đường vi phạm giới hạn: Đạt.")
    print("Có lý do khi không tìm được tuyến thỏa ràng buộc: Đạt.")


def check_invalid_inputs(
    graph: nx.MultiDiGraph,
    source,
    target,
) -> None:
    """Kiểm tra các đầu vào sai được dịch vụ và thuật toán phát hiện."""

    print("\n========== 3.7.5 - KIỂM TRA ĐẦU VÀO KHÔNG HỢP LỆ ==========")

    # Hai trường hợp đầu được kiểm tra trực tiếp tại route_service.py.
    expect_exception(
        "Tên thuật toán không phải chuỗi",
        TypeError,
        lambda: find_route(
            graph=graph,
            source=source,
            target=target,
            algorithm=123,
        ),
    )
    expect_exception(
        "Tên thuật toán không được hỗ trợ",
        ValueError,
        lambda: find_route(
            graph=graph,
            source=source,
            target=target,
            algorithm="bellman-ford",
        ),
    )

    # Các trường hợp sau được kiểm tra bởi lớp xác thực đầu vào của thuật toán.
    expect_exception(
        "Đồ thị đầu vào không đúng kiểu",
        TypeError,
        lambda: find_route(
            graph=None,
            source=source,
            target=target,
            algorithm="dijkstra",
        ),
    )

    missing_node_error = (ValueError, nx.NodeNotFound)
    expect_exception(
        "Nút xuất phát không tồn tại",
        missing_node_error,
        lambda: find_route(
            graph=graph,
            source="__nut_xuat_phat_khong_ton_tai__",
            target=target,
            algorithm="dijkstra",
        ),
    )
    expect_exception(
        "Nút đích không tồn tại",
        missing_node_error,
        lambda: find_route(
            graph=graph,
            source=source,
            target="__nut_dich_khong_ton_tai__",
            algorithm="astar",
        ),
    )

    expect_exception(
        "Giới hạn chiều dài âm",
        ValueError,
        lambda: RouteConstraints(max_length_m=-1.0),
    )

    invalid_waypoint_constraints = RouteConstraints(
        required_waypoints=("__nut_trung_gian_khong_ton_tai__",)
    )
    expect_exception(
        "Điểm trung gian không tồn tại",
        missing_node_error,
        lambda: find_route(
            graph=graph,
            source=source,
            target=target,
            algorithm="astar",
            constraints=invalid_waypoint_constraints,
        ),
    )


def main() -> None:
    """Chạy toàn bộ kiểm thử dịch vụ tìm đường."""

    print("\n========== KIỂM THỬ TÍCH HỢP DỊCH VỤ TÌM ĐƯỜNG ==========")

    # Tải đồ thị đúng một lần và dùng lại trong toàn bộ kịch bản.
    graph = load_graph(PROCESSED_GRAPH_FILE)
    ensure(
        isinstance(graph, nx.MultiDiGraph),
        "Đồ thị đã tải không phải kiểu MultiDiGraph.",
    )

    print("Đọc đồ thị giao thông thành công.")
    print("Số nút:", graph.number_of_nodes())
    print("Số cạnh:", graph.number_of_edges())

    source, target = select_test_nodes(graph)
    ensure(source != target, "Nút xuất phát và nút đích phải khác nhau.")

    baseline_result = find_route(
        graph=graph,
        source=source,
        target=target,
        algorithm="dijkstra",
    )
    verify_found_route(graph, baseline_result, "Tuyến đường cơ sở")

    print("Nút xuất phát:", source)
    print("Nút đích:", target)
    print(f"Thời gian tuyến cơ sở: {baseline_result.total_time_s:.6f} giây")
    print(f"Chiều dài tuyến cơ sở: {baseline_result.total_distance_m:.6f} mét")

    # Tạo một kịch bản độc lập; đồ thị gốc phải được giữ nguyên.
    traffic_state = TrafficNetworkState(
        graph,
        scenario_name="Kịch bản kiểm thử tích hợp dịch vụ",
    )
    changed_edge = baseline_result.edge_path[0]
    old_edge_time = float(
        graph[changed_edge[0]][changed_edge[1]][changed_edge[2]]["travel_time"]
    )

    traffic_state.increase_travel_time(
        edge=changed_edge,
        factor=1.5,
    )
    updated_graph = traffic_state.graph
    new_edge_time = float(
        updated_graph[changed_edge[0]][changed_edge[1]][changed_edge[2]]["travel_time"]
    )

    ensure(
        isclose(new_edge_time, old_edge_time * 1.5, rel_tol=1e-9, abs_tol=1e-6),
        "Thời gian cạnh không được cập nhật đúng hệ số.",
    )
    ensure(
        isclose(
            float(graph[changed_edge[0]][changed_edge[1]][changed_edge[2]]["travel_time"]),
            old_edge_time,
            rel_tol=1e-9,
            abs_tol=1e-6,
        ),
        "Đồ thị gốc bị thay đổi khi cập nhật kịch bản.",
    )

    print("\n========== KẾT QUẢ TRÊN MẠNG BIẾN ĐỘNG ==========")
    print("Đã cập nhật thời gian di chuyển trên một cạnh.")
    print("Cạnh được cập nhật:", changed_edge)

    dynamic_dijkstra = find_route(
        graph=updated_graph,
        source=source,
        target=target,
        algorithm="dijkstra",
    )
    dynamic_a_star = find_route(
        graph=updated_graph,
        source=source,
        target=target,
        algorithm="astar",
    )

    verify_found_route(updated_graph, dynamic_dijkstra, "Dijkstra trên mạng biến động")
    verify_found_route(updated_graph, dynamic_a_star, "A* trên mạng biến động")

    print("Dijkstra - Có tìm được đường: Có")
    print(f"Dijkstra - Tổng thời gian: {dynamic_dijkstra.total_time_s:.6f} giây")
    print("A* - Có tìm được đường: Có")
    print(f"A* - Tổng thời gian: {dynamic_a_star.total_time_s:.6f} giây")

    ensure(
        isclose(
            dynamic_dijkstra.total_time_s,
            dynamic_a_star.total_time_s,
            rel_tol=1e-9,
            abs_tol=1e-6,
        ),
        "Dijkstra và A* không cho cùng chi phí trên mạng biến động.",
    )
    print("Hai thuật toán có cùng tổng thời gian: Có")

    # 3.7.4: Lựa chọn thuật toán và điều phối bộ ràng buộc.
    check_algorithm_selection(updated_graph, source, target)
    check_constraint_dispatch(
        updated_graph,
        source,
        target,
        baseline_result,
    )

    # 3.7.5: Không có đường đi, không có tuyến thỏa ràng buộc và đầu vào sai.
    check_unreachable_route(updated_graph, source, target)
    check_no_feasible_constraint(updated_graph, source, target)
    check_invalid_inputs(updated_graph, source, target)

    # Khôi phục kịch bản và xác nhận kết quả trở về đúng tuyến cơ sở.
    traffic_state.reset()
    restored_result = find_route(
        graph=traffic_state.graph,
        source=source,
        target=target,
        algorithm="dijkstra",
    )
    verify_found_route(traffic_state.graph, restored_result, "Tuyến đường sau khôi phục")

    ensure(
        traffic_state.graph.number_of_edges() == graph.number_of_edges(),
        "Số cạnh không được khôi phục đúng sau reset.",
    )
    ensure(
        isclose(
            restored_result.total_time_s,
            baseline_result.total_time_s,
            rel_tol=1e-9,
            abs_tol=1e-6,
        ),
        "Kết quả sau khôi phục khác với tuyến cơ sở.",
    )

    print("\n========== KIỂM TRA KHÔI PHỤC MẠNG ==========")
    print("Đã khôi phục mạng giao thông.")
    print("Kết quả giống tuyến cơ sở: Có")
    print("\nHoàn thành kiểm thử tích hợp dịch vụ tìm đường.")


if __name__ == "__main__":
    main()
