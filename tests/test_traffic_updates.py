from copy import deepcopy
from math import isclose

from config.paths import PROCESSED_GRAPH_FILE
from src.route_planner.graph.osm_loader import load_graph
from src.route_planner.graph.traffic_updater import TrafficNetworkState
from src.route_planner.algorithms.dijkstra import dijkstra
from src.route_planner.algorithms.a_star import a_star
from tests.test_routing import select_test_nodes, verify_route_result


def _assert(condition: bool, message: str) -> None:
    """Dừng kiểm thử ngay khi một điều kiện không đạt."""

    if not condition:
        raise AssertionError(message)


def main() -> None:
    print("\n========== KIỂM THỬ MẠNG GIAO THÔNG BIẾN ĐỘNG ==========")

    # Một lần tải duy nhất; các kịch bản chỉ làm việc trên bản sao.
    base_graph = load_graph(PROCESSED_GRAPH_FILE)
    print("Đọc đồ thị cơ sở thành công.")
    print("Số nút:", base_graph.number_of_nodes())
    print("Số cạnh ban đầu:", base_graph.number_of_edges())

    source, target = select_test_nodes(base_graph)
    baseline = dijkstra(base_graph, source, target)
    _assert(baseline.found, "Không tìm được tuyến cơ sở để kiểm thử.")
    _assert(len(baseline.edge_path) >= 6, "Tuyến cơ sở quá ngắn để tạo kịch bản.")

    print("Nút xuất phát:", source)
    print("Nút đích:", target)
    print(f"Thời gian tuyến cơ sở: {baseline.total_time_s:.2f} giây")
    print(f"Chiều dài tuyến cơ sở: {baseline.total_distance_m:.2f} mét")

    state = TrafficNetworkState(
        base_graph,
        scenario_name="Kịch bản mô phỏng ùn tắc và đóng đường",
    )

    # Chọn các cạnh khác nhau trên tuyến cơ sở để từng thao tác dễ quan sát.
    edge_for_time_increase = baseline.edge_path[0]
    edge_for_speed_reduction = baseline.edge_path[1]
    edge_for_bulk_update_1 = baseline.edge_path[2]
    edge_for_bulk_update_2 = baseline.edge_path[3]
    edge_for_closure = baseline.edge_path[-1]
    modified_edges = (
        edge_for_time_increase,
        edge_for_speed_reduction,
        edge_for_bulk_update_1,
        edge_for_bulk_update_2,
        edge_for_closure,
    )
    original_attributes = {
        edge: deepcopy(base_graph[edge[0]][edge[1]][edge[2]])
        for edge in modified_edges
    }

    print("\n========== 1. TĂNG THỜI GIAN TRÊN MỘT CẠNH ==========")
    old_time = float(base_graph[edge_for_time_increase[0]][edge_for_time_increase[1]][edge_for_time_increase[2]]["travel_time"])
    state.increase_travel_time(edge_for_time_increase, factor=1.5)
    new_time = float(state.graph[edge_for_time_increase[0]][edge_for_time_increase[1]][edge_for_time_increase[2]]["travel_time"])
    print("Cạnh được cập nhật:", edge_for_time_increase)
    print(f"Thời gian trước: {old_time:.2f} giây")
    print(f"Thời gian sau: {new_time:.2f} giây")
    _assert(isclose(new_time, old_time * 1.5, rel_tol=1e-9), "Tăng thời gian cạnh không chính xác.")

    print("\n========== 2. GIẢM TỐC ĐỘ TRÊN MỘT CẠNH ==========")
    attributes = state.graph[edge_for_speed_reduction[0]][edge_for_speed_reduction[1]][edge_for_speed_reduction[2]]
    old_speed = float(attributes["speed_kph"])
    new_speed = old_speed * 0.5
    old_time = float(attributes["travel_time"])
    length = float(attributes["length"])
    state.reduce_speed(edge_for_speed_reduction, new_speed)
    updated_attributes = state.graph[edge_for_speed_reduction[0]][edge_for_speed_reduction[1]][edge_for_speed_reduction[2]]
    expected_time = length / (new_speed / 3.6)
    print("Cạnh được cập nhật:", edge_for_speed_reduction)
    print(f"Tốc độ trước: {old_speed:.2f} km/h")
    print(f"Tốc độ sau: {float(updated_attributes['speed_kph']):.2f} km/h")
    print(f"Thời gian trước: {old_time:.2f} giây")
    print(f"Thời gian sau: {float(updated_attributes['travel_time']):.2f} giây")
    _assert(isclose(float(updated_attributes["travel_time"]), expected_time, rel_tol=1e-9), "Tính lại thời gian sau khi giảm tốc độ không chính xác.")

    print("\n========== 3. THAY ĐỔI TRỌNG SỐ NHIỀU CẠNH ==========")
    old_bulk_times = {
        edge_for_bulk_update_1: float(state.graph[edge_for_bulk_update_1[0]][edge_for_bulk_update_1[1]][edge_for_bulk_update_1[2]]["travel_time"]),
        edge_for_bulk_update_2: float(state.graph[edge_for_bulk_update_2[0]][edge_for_bulk_update_2[1]][edge_for_bulk_update_2[2]]["travel_time"]),
    }
    state.apply_travel_time_multipliers(
        {
            edge_for_bulk_update_1: 1.4,
            edge_for_bulk_update_2: 1.8,
        }
    )
    for edge, factor in ((edge_for_bulk_update_1, 1.4), (edge_for_bulk_update_2, 1.8)):
        current_time = float(state.graph[edge[0]][edge[1]][edge[2]]["travel_time"])
        print(f"Cạnh {edge}: {old_bulk_times[edge]:.2f} -> {current_time:.2f} giây")
        _assert(isclose(current_time, old_bulk_times[edge] * factor, rel_tol=1e-9), f"Cập nhật trọng số cạnh {edge} không chính xác.")

    print("\n========== 4. ĐÓNG MỘT CẠNH ==========")
    original_closed_attributes = deepcopy(
        base_graph[edge_for_closure[0]][edge_for_closure[1]][edge_for_closure[2]]
    )
    edge_count_before_close = state.graph.number_of_edges()
    state.close_edge(edge_for_closure)
    print("Cạnh đã đóng:", edge_for_closure)
    print("Số cạnh trước khi đóng:", edge_count_before_close)
    print("Số cạnh sau khi đóng:", state.graph.number_of_edges())
    _assert(not state.graph.has_edge(*edge_for_closure), "Cạnh đã đóng vẫn còn trong đồ thị hoạt động.")
    _assert(state.graph.number_of_edges() == edge_count_before_close - 1, "Số cạnh không giảm đúng một cạnh.")

    print("\n========== 5. TÌM ĐƯỜNG TRÊN MẠNG ĐÃ BIẾN ĐỘNG ==========")
    changed_dijkstra = dijkstra(state.graph, source, target)
    changed_astar = a_star(state.graph, source, target)

    for result in (changed_dijkstra, changed_astar):
        print(f"\nThuật toán: {result.algorithm}")
        print("Có tìm được đường:", "Có" if result.found else "Không")
        if result.found:
            print(f"Tổng thời gian: {result.total_time_s:.2f} giây")
            print(f"Tổng chiều dài: {result.total_distance_m:.2f} mét")
            valid, message = verify_route_result(state.graph, result)
            print("Kiểm tra đường đi:", message)
            _assert(valid, f"Đường đi của {result.algorithm} không hợp lệ.")
            _assert(edge_for_closure not in result.edge_path, "Đường đi vẫn sử dụng cạnh đã đóng.")
        else:
            print("Lý do:", result.failure_reason)

    if changed_dijkstra.found and changed_astar.found:
        _assert(
            isclose(changed_dijkstra.total_time_s, changed_astar.total_time_s, rel_tol=1e-9, abs_tol=1e-6),
            "Dijkstra và A* không tìm được cùng chi phí trên mạng biến động.",
        )
        print("Hai thuật toán có cùng tổng thời gian: Có")

    print("\n========== 6. MỞ LẠI CẠNH ĐÃ ĐÓNG ==========")
    state.reopen_edge(edge_for_closure)
    restored_attributes = state.graph[edge_for_closure[0]][edge_for_closure[1]][edge_for_closure[2]]
    print("Cạnh đã mở lại:", edge_for_closure)
    _assert(state.graph.has_edge(*edge_for_closure), "Cạnh không được thêm lại sau khi mở.")
    _assert(restored_attributes == original_closed_attributes, "Thuộc tính cạnh không được khôi phục chính xác.")
    print("Khôi phục đầy đủ thuộc tính cạnh: Có")
    print("Số cạnh sau khi mở lại:", state.graph.number_of_edges())

    print("\n========== 7. THÊM MỘT CẠNH MỚI ==========")
    sample_edge = baseline.edge_path[0]
    sample_attributes = base_graph[sample_edge[0]][sample_edge[1]][sample_edge[2]]
    new_edge_key = "scenario_added_edge"
    while state.graph.has_edge(sample_edge[0], sample_edge[1], new_edge_key):
        new_edge_key += "_new"

    new_edge = state.add_edge(
        u=sample_edge[0],
        v=sample_edge[1],
        key=new_edge_key,
        length_m=float(sample_attributes["length"]),
        speed_kph=float(sample_attributes["speed_kph"]),
        extra_attributes={"highway": sample_attributes.get("highway", "unknown"), "scenario_added": True},
    )
    print("Cạnh mới:", new_edge)
    print("Số cạnh sau khi thêm:", state.graph.number_of_edges())
    _assert(state.graph.has_edge(*new_edge), "Cạnh mới chưa được thêm vào đồ thị.")

    print("\n========== 8. KIỂM TRA ĐỒ THỊ GỐC VÀ KHÔI PHỤC ==========")
    original_edge_count = base_graph.number_of_edges()
    _assert(state.base_graph.number_of_edges() == original_edge_count, "Bản sao đồ thị gốc không giữ đúng số cạnh.")
    for edge, expected_attributes in original_attributes.items():
        actual_attributes = base_graph[edge[0]][edge[1]][edge[2]]
        _assert(
            actual_attributes == expected_attributes,
            f"Đồ thị gốc bị thay đổi tại cạnh {edge}.",
        )
    print("Đồ thị gốc không bị thay đổi: Có")

    change_count_before_reset = len(state.change_log)
    state.reset()
    print("Đã khôi phục kịch bản về đồ thị cơ sở.")
    print("Số cạnh sau khi khôi phục:", state.graph.number_of_edges())
    _assert(state.graph.number_of_edges() == base_graph.number_of_edges(), "Khôi phục số cạnh không chính xác.")
    _assert(not state.closed_edges, "Vẫn còn cạnh được đánh dấu đã đóng sau khi khôi phục.")

    reset_result = dijkstra(state.graph, source, target)
    _assert(reset_result.found, "Không tìm được đường sau khi khôi phục.")
    _assert(
        isclose(reset_result.total_time_s, baseline.total_time_s, rel_tol=1e-9, abs_tol=1e-6),
        "Kết quả tìm đường sau khi khôi phục khác với tuyến cơ sở.",
    )

    print("Thời gian tuyến đường sau khôi phục:", f"{reset_result.total_time_s:.2f} giây")
    print("Kết quả sau khôi phục giống tuyến cơ sở: Có")
    print("Số thao tác đã thực hiện trước khi khôi phục:", change_count_before_reset)
    print("\nHoàn thành kiểm thử mạng giao thông biến động.")


if __name__ == "__main__":
    main()
