# Kiểm tra dữ liệu, xây dựng tốc độ và tính thời gian di chuyển
import networkx as nx
import osmnx as ox
from math import isfinite
from statistics import mean
from config.settings import HIGHWAY_SPEEDS_KPH, FALLBACK_SPEED_KPH


# 1: XÁC THỰC MẠNG LƯỚI ĐƯỜNG BỘ
def validate_road_network(graph: nx.MultiDiGraph) -> None:
    # Kiểm tra dữ liệu đầu vào
    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError("Đồ thị đầu vào phải và MultiDiGraph")
    if graph.number_of_edges() == 0:
        raise ValueError("Đồ thị không có cạnh giao thông")

    invalid_length_edges = []
    missing_highway_edges = []

    for u, v, key, attributes in graph.edges(keys=True, data=True):
        # Kiểm tra chiều dài cạnh
        length = attributes.get("length")

        try:
            length = float(length)

            if not isfinite(length) or length <= 0:
                invalid_length_edges.append((u, v, key))
        except (TypeError, ValueError):
            invalid_length_edges.append((u, v, key))

        # Kiểm tra loại đường
        highway = attributes.get("highway")

        if highway is None or highway == "" or (isinstance(highway, (list, tuple)) and len(highway) == 0):
            missing_highway_edges.append((u, v, key))

    if invalid_length_edges:
        raise ValueError(f"Có cạnh thiếu hoặc có chiều dài không hợp lệ: {invalid_length_edges[:5]}")

    if missing_highway_edges:
        raise ValueError(f"Có cạnh thiếu thuộc tính highway: {missing_highway_edges[:5]}")

    print("Kiểm tra dữ liệu đầu vào thành công")
    print("Số cạnh hợp lệ: ", graph.number_of_edges())


# 2: XÂY DỰNG TRỌNG SỐ LƯU LƯỢNG GIAO THÔNG
def build_traffic_weights(graph: nx.MultiDiGraph) -> nx.MultiDiGraph:
    # Kiểm tra dữ liệu đầu vào
    validate_road_network(graph)

    # Sao chép đồ thị để không thay đổi dữ liệu gốc
    weighted_graph = graph.copy()

    # Bổ sung tốc độ ước tính cho từng cạnh
    weighted_graph = ox.routing.add_edge_speeds(weighted_graph, hwy_speeds=HIGHWAY_SPEEDS_KPH, fallback=FALLBACK_SPEED_KPH)

    # Tính thời gian di chuyển cho từng cạnh
    weighted_graph = ox.routing.add_edge_travel_times(weighted_graph)

    # Kiểm tra kết quả sai khi xây dựng trọng số
    for u, v, key, attributes in weighted_graph.edges(keys=True, data=True):
        speed = attributes.get("speed_kph")
        travel_time = attributes.get("travel_time")

        if speed is None or travel_time is None:
            raise ValueError(f"Cạnh ({u}, {v}, {key}) thiếu trọng số")

        speed = float(speed)
        travel_time = float(travel_time)

        if not isfinite(speed) or speed <= 0:
            raise ValueError(f"Tốc độ không hợp lệ tại cạnh ({u}, {v}, {key})")

        if not isfinite(travel_time) or travel_time <= 0:
            raise ValueError(f"Thời gian di chuyển không hợp lệ tại cạnh ({u}, {v}, {key})")

    print("Xây dựng trọng số giao thông thành công.")
    return weighted_graph


# 3: THỐNG KẾ KẾT QUẢ TRỌNG SỐ
def analyze_weight_results(graph: nx.MultiDiGraph) -> None:
    speeds = []
    travel_times = []

    highway_speed_groups = {}

    for u, v, key, attributes in graph.edges(keys=True,data=True):

        speed = float(attributes["speed_kph"])
        travel_time = float(attributes["travel_time"])

        speeds.append(speed)
        travel_times.append(travel_time)

        # Lấy loại đường
        highway = attributes.get("highway")

        # Nếu highway là danh sách, lấy phần tử đầu tiên
        if isinstance(highway, (list, tuple)):
            highway = highway[0]

        highway = str(highway)

        if highway not in highway_speed_groups:
            highway_speed_groups[highway] = []

        highway_speed_groups[highway].append(speed)

    total_edges = graph.number_of_edges()

    print("\n========== KẾT QUẢ TRỌNG SỐ GIAO THÔNG ==========")

    print("Tổng số cạnh:", total_edges)

    print("Số cạnh có tốc độ:", len(speeds))
    print("Số cạnh có thời gian di chuyển:", len(travel_times))

    print("\n--- THỐNG KÊ TỐC ĐỘ ---")

    print(f"Tốc độ thấp nhất: {min(speeds):.2f} km/h")
    print(f"Tốc độ cao nhất: {max(speeds):.2f} km/h")
    print(f"Tốc độ trung bình: {mean(speeds):.2f} km/h")

    print("\n--- THỐNG KÊ THỜI GIAN DI CHUYỂN ---")

    print(f"Thời gian thấp nhất: {min(travel_times):.2f} giây")
    print(f"Thời gian cao nhất: {max(travel_times):.2f} giây")
    print(f"Thời gian trung bình: {mean(travel_times):.2f} giây")

    print("\n--- TỐC ĐỘ THEO LOẠI ĐƯỜNG ---")

    for highway, group_speeds in sorted(highway_speed_groups.items()):

        print(f"{highway}: "
            f"{len(group_speeds)} cạnh, "
            f"tốc độ trung bình {mean(group_speeds):.2f} km/h")

    # Hiển thị một cạnh mẫu
    sample_u, sample_v, sample_key, sample_data = next(iter(graph.edges(keys=True, data=True)))

    print("\n--- THÔNG TIN MỘT CẠNH MẪU ---")

    print("Nút đầu:", sample_u)
    print("Nút cuối:", sample_v)
    print("Khóa cạnh:", sample_key)

    print("Loại đường:", sample_data.get("highway"))
    print(f"Chiều dài: {float(sample_data['length']):.2f} mét")

    print(f"Tốc độ: {float(sample_data['speed_kph']):.2f} km/h")

    print(f"Thời gian di chuyển: "
        f"{float(sample_data['travel_time']):.2f} giây")

    print("=" * 50)
