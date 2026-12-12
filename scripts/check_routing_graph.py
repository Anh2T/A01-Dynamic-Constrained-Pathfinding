# Kiểm tra dữ liệu và lựa chọn nút thử nghiệm
from pathlib import Path
from math import isfinite, isclose
import networkx as nx
import osmnx as ox
from config.paths import PROCESSED_GRAPH_FILE
from config.settings import REQUIRED_EDGE_ATTRIBUTES, MAX_SPEED_KPH
from src.route_planner.graph.osm_loader import load_graph
from src.route_planner.graph.graph_analyzer import analyze_basic_info

# 1. XÁC THỰC TRỌNG SỐ CẠNH
def validate_edge_weights(graph):
    print("\n========== EDGE WEIGHT VALIDATION ==========")

    missing_attributes = {attribute: 0 for attribute in REQUIRED_EDGE_ATTRIBUTES}

    invalid_edges = []
    inconsistent_edges = []
    speed_values = []
    travel_time_values = []

    for u, v, key, attributes in graph.edges(keys=True, data=True):
        missing = [attribute for attribute in REQUIRED_EDGE_ATTRIBUTES if attribute not in attributes or attributes[attribute] is None]

        if missing:
            for attribute in missing:
                missing_attributes[attribute] += 1
            continue

        try:
            travel_time = float(attributes["travel_time"])
            length = float(attributes["length"])
            speed_kph = float(attributes["speed_kph"])
        except (TypeError, ValueError):
            invalid_edges.append((u, v, key, "Không chuyển được thuộc tính sang số"))
            continue

        if (not isfinite(travel_time) or not isfinite(length) or not isfinite(speed_kph)):
            invalid_edges.append((u, v, key, "Có giá trị NaN hoặc vô hạn"))
            continue

        if (travel_time < 0 or length < 0 or speed_kph <= 0):
            invalid_edges.append((u, v, key, "Trọng số hoặc thuộc tính không hợp lệ"))
            continue

        speed_values.append(speed_kph)
        travel_time_values.append(travel_time)

        # Kiểm tra travel_time có khớp với length / speed hay không.
        if length > 0 and travel_time > 0:
            expected_time = (length / (speed_kph / 3.6))
            if not isclose(travel_time, expected_time, rel_tol=0.01, abs_tol=0.01):
                inconsistent_edges.append((u, v, key, travel_time, expected_time))

    print("Các thuộc tính bị thiếu:")
    for attribute, count in missing_attributes.items():
        print(f"{attribute}: {count}")

    print(f"Các cạnh không hợp lệ: {len(invalid_edges)}")
    print(f"Các cạnh travel_time không nhất quán: {len(inconsistent_edges)}")

    if speed_values:
        actual_max_speed = max(speed_values)
        print(f"Tốc độ nhỏ nhất: {min(speed_values):.2f} km/h")
        print(f"Tốc độ lớn nhất: {actual_max_speed:.2f} km/h")
        print(f"travel_time nhỏ nhất: "f"{min(travel_time_values):.4f} seconds")
        print(f"travel_time lớn nhất: {max(travel_time_values):.4f} seconds")
        print(f"Tốc độ tối đa dự kiến: {MAX_SPEED_KPH:.2f} km/h")

        if actual_max_speed > MAX_SPEED_KPH:
            print("\nWARNING: Có cạnh có speed_kph lớn hơn tốc độ tối đa của dự án")
            print("Cần kiểm tra và thống nhất lại dữ liệu trước khi sử dụng heuristic A*")

        else:
            print("\nXác thực tốc độ: ĐẠT")

    if invalid_edges:
        print("\nCác ví dụ về cạnh không hợp lệ:")
        for edge in invalid_edges[:5]:
            print(edge)

    if inconsistent_edges:
        print("\nCác ví dụ về cạnh không nhất quán:")
        for edge in inconsistent_edges[:5]:
            print(edge)

    has_missing = any(count > 0 for count in missing_attributes.values())

    return (not has_missing and len(invalid_edges) == 0, len(inconsistent_edges) == 0)


# 2. TÌM THÀNH PHẦN LIÊN THÔNG MẠNH LỚN NHẤT
def inspect_strongly_connected_component(graph):

    print("\n========== CÁC THÀNH PHẦN LIÊN THÔNG MẠNH ==========")

    components = list(nx.strongly_connected_components(graph))
    print(f"Số hiệu SCCs: {len(components)}")

    if not components:
        raise ValueError("Đồ thị không có nút")

    largest_component = max(components, key=len)
    print(f"Kích thước SCC lớn nhất: {len(largest_component)}")

    candidate_nodes = sorted(largest_component, key=lambda node: str(node))
    
    print("\nCác nút ứng viên:")
    for node_id in candidate_nodes[:12]:
        attributes = graph.nodes[node_id]
        longitude = float(attributes["x"])
        latitude = float(attributes["y"])
        print(
            f"ID nút: {node_id} | "
            f"Kinh độ: {longitude:.7f} | "
            f"Vĩ độ: {latitude:.7f}"
        )

    if len(candidate_nodes) >= 2:
        source = candidate_nodes[0]
        target = candidate_nodes[-1]
        print("\nCác nút kiểm thử được đề xuất:")
        print(f"NÚT NGUỒN = {source}")
        print(f"NÚT ĐÍCH = {target}")
        print("Hai nút này thuộc cùng SCC lớn nhất, nên tồn tại đường đi có hướng giữa chúng")

# MAIN
def main():

    print("========== KIỂM TRA SƠ ĐỒ ĐỊNH TUYẾN ==========")
    print(f"File đồ thị: {PROCESSED_GRAPH_FILE}")

    graph = load_graph(PROCESSED_GRAPH_FILE)
    print("\nTải đồ thị hoàn tất")

    analyze_basic_info(graph)

    weights_valid, times_consistent = (validate_edge_weights(graph))

    inspect_strongly_connected_component(graph)

    print("\n========== KIỂM TRA CUỐI CÙNG ==========")
    print(f"Xác thực trọng số: {'ĐẠT' if weights_valid else 'KHÔNG ĐẠT'}")
    print(f"Tính ổn định của thời gian di chuyển: {'ĐẠT' if times_consistent else 'KHÔNG ĐẠT'}")


if __name__ == "__main__":
    main()