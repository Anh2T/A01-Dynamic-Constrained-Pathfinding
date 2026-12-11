# Các hàm xử lý và kiểm tra dữ liệu
from math import isfinite
import networkx as nx

# 1. CHUẨN HÓA CÁC THUỘC TÍNH CỦA NÚT
def normalize_node_attributes(graph: nx.MultiDiGraph) -> None:
    for node_id, attributes in graph.nodes(data=True):
        if "x" in attributes:
            attributes["x"] = float(attributes["x"])

        if "y" in attributes:
                    attributes["y"] = float(attributes["y"])

        if "street_count" in attributes:
              attributes["street_count"] = int(attributes["street_count"])

    print("Đã chuẩn hoá thuộc tính các nút")

# 2. CHUẨN HOÁ CÁC THUỘC TÍNH CỦA CẠNH
def normalize_edge_attributes(graph: nx.MultiDiGraph) -> None:
    numeric_attributes = ["length", "speed_kph", "travel_time"]

    for u, v, key, attributes in graph.edges(keys=True, data=True):
          for attribute in numeric_attributes:
                if attribute not in attributes:
                      continue
                attributes[attribute] = float(attributes[attribute])

    print("Đã chuẩn hoá thuộc tính các cạnh")

# 3. KIỂM TRA CẤU TRÚC ĐỒ THỊ
def validate_graph_structure(graph: nx.MultiDiGraph) -> None:
    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError("Dữ liệu không có kiểu MultiDiGraph")
    if graph.number_of_nodes() == 0:
        raise ValueError("Đồ thị không có nút")
    if graph.number_of_edges() == 0:
         raise ValueError("Đồ thị không có cạnh")
    if graph.graph.get("crs") is None:
        raise ValueError("Đồ thị chưa khai báo CRS.")

    print("Cấu trúc đồ thị hợp lệ.")
    print("Số nút:", graph.number_of_nodes())
    print("Số cạnh:", graph.number_of_edges())
    print("Hệ tọa độ:", graph.graph.get("crs"))

# 4. KIỂM TRA NÚT
def validate_nodes(graph: nx.MultiDiGraph) -> None:
    invalid_nodes = []
    for node_id, attributes in graph.nodes(data=True):
        required_attributes = ["x", "y", "street_count"]
        missing_attributes = [attribute for attribute in required_attributes if attribute not in attributes]
        if missing_attributes:
            invalid_nodes.append((node_id, missing_attributes))
            continue

        x = attributes["x"]
        y = attributes["y"]
        street_count = attributes["street_count"]

        if not isfinite(x) or not isfinite(y):
            invalid_nodes.append((node_id, "Toạ độ không hợp lệ"))
            continue
        if not -180 <= x <= 180:
            invalid_nodes.append((node_id, "Kinh độ nằm ngoài phạm vi hợp lệ"))

        if not -90 <= y <= 90:
            invalid_nodes.append((node_id, "Vĩ độ nằm ngoài phạm vi hợp lệ"))

        if street_count < 0:
            invalid_nodes.append((node_id, "street_count không hợp lệ"))

    if invalid_nodes:
        raise ValueError(
            f"Phát hiện {len(invalid_nodes)} nút không hợp lệ. "
            f"Ví dụ: {invalid_nodes[:5]}"
        )

    print("Tất cả các nút đều hợp lệ.")

# 5. KIỂM TRA CẠNH
def validate_edges(graph: nx.MultiDiGraph) -> dict:
    required_attributes = ["length", "highway", "speed_kph", "travel_time"]
    invalid_edges = []
    short_edges = []

    for u, v, key, attributes in graph.edges(keys=True, data=True):
        missing_attributes = [attribute for attribute in required_attributes if attribute not in attributes or attributes[attribute] is None]

        if missing_attributes:
            invalid_edges.append((u, v, key, missing_attributes))
            continue

        length = attributes["length"]
        speed = attributes["speed_kph"]
        travel_time = attributes["travel_time"]

        numeric_values = [length, speed, travel_time]

        if not all(isfinite(value) for value in numeric_values):
            invalid_edges.append((u, v, key, "Giá trị không hữu hạn"))
            continue

        if length <= 0 or speed <= 0 or travel_time <= 0:
            invalid_edges.append((u, v, key, "Giá trị phải lớn hơn 0"))
            continue

        if length < 1.0:
            short_edges.append((u, v, length))

    if invalid_edges: 
        raise ValueError(
            f"Phát hiện {len(invalid_edges)} cạnh không hợp lệ"
            f"Ví dụ: {invalid_edges[:5]}"
        )
    
    print("Tất cả các cạnh đều có trọng số hợp lệ.")

    print("Số cạnh có chiều dài dưới 1 mét:",
          len(short_edges))

    print("Một số cạnh ngắn bất thường:")

    for edge in short_edges[:10]:
        print(edge)

    return {
        "invalid_edges": len(invalid_edges),
        "short_edges": len(short_edges)
    }


# 6. TỔNG HỢP
def preprocess_graph(graph: nx.MultiDiGraph) -> tuple[nx.MultiDiGraph, dict]:
    print("\n========== BẮT ĐẦU TIỀN XỬ LÝ ĐỒ THỊ ==========")

    # Kiểm tra cấu trúc ban đầu
    validate_graph_structure(graph)

    # Tạo bản sao để bảo vệ dữ liệu đầu vào
    processed_graph = graph.copy()

    # Chuẩn hóa thuộc tính nút
    normalize_node_attributes(processed_graph)

    # Chuẩn hóa thuộc tính cạnh
    normalize_edge_attributes(processed_graph)

    # Kiểm tra nút
    validate_nodes(processed_graph)

    # Kiểm tra cạnh
    edge_report = validate_edges(processed_graph)

    print("\nTiền xử lý dữ liệu hoàn tất.")

    return processed_graph, edge_report
