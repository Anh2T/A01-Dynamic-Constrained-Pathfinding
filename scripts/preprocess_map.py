# Điều phối quá trình, đọc file, gọi hàm xử lý và lưu kết quả
from pathlib import Path
import osmnx as ox
from src.route_planner.graph.graph_preprocessor import preprocess_graph
from config.paths import WEIGHTED_GRAPH_FILE, PROCESSED_GRAPH_FILE, ensure_project_directories

# PROJECT_ROOT = Path(__file__).resolve().parents[1]
# OUTPUT_DIR = (PROJECT_ROOT/"data"/"processed")
# INPUT_FILE = (OUTPUT_DIR/"nt_road_network_weighted.graphml")
# OUTPUT_FILE = (OUTPUT_DIR/"nt_road_network_processed.graphml")

def main():

    print("========== TIỀN XỬ LÝ DỮ LIỆU GIAO THÔNG ==========")

    # Kiểm tra file đầu vào
    if not WEIGHTED_GRAPH_FILE.exists():
        raise FileNotFoundError(f"Không tìm thấy dữ liệu đầu vào: {WEIGHTED_GRAPH_FILE}")

    # Đọc đồ thị đã có trọng số
    print("\nĐang đọc dữ liệu mạng giao thông...")

    graph = ox.io.load_graphml(filepath=WEIGHTED_GRAPH_FILE)

    print("Đọc dữ liệu thành công.")
    print("Số nút:", graph.number_of_nodes())
    print("Số cạnh:", graph.number_of_edges())

    # Tiền xử lý đồ thị
    processed_graph, edge_report = preprocess_graph(graph)

    # Tạo thư mục lưu dữ liệu
    ensure_project_directories()

    # Lưu đồ thị đã tiền xử lý
    print("\nĐang lưu dữ liệu đã chuẩn hóa...")

    ox.io.save_graphml(processed_graph,filepath=PROCESSED_GRAPH_FILE)

    print("Lưu dữ liệu thành công.")

    # Đọc lại file để kiểm tra
    print("\nĐang kiểm tra dữ liệu sau khi lưu...")

    loaded_graph = ox.io.load_graphml(filepath=PROCESSED_GRAPH_FILE)

    # Kiểm tra số nút
    if (loaded_graph.number_of_nodes()!= processed_graph.number_of_nodes()):
        raise RuntimeError("Số nút thay đổi sau khi lưu dữ liệu.")

    # Kiểm tra số cạnh
    if (loaded_graph.number_of_edges()!= processed_graph.number_of_edges()):
        raise RuntimeError("Số cạnh thay đổi sau khi lưu dữ liệu.")

    # Kiểm tra trọng số sau khi đọc lại
    missing_weights = 0

    for u, v, key, attributes in loaded_graph.edges(keys=True,data=True):

        required_weights = ["length", "speed_kph", "travel_time"]

        if any(attribute not in attributes for attribute in required_weights):
            missing_weights += 1

    if missing_weights > 0:
        raise RuntimeError(f"Có {missing_weights} cạnh bị thiếu trọng số.")

    # Báo cáo kết quả
    print("\n========== KẾT QUẢ TIỀN XỬ LÝ ==========")

    print("Tổng số nút:", loaded_graph.number_of_nodes())
    print("Tổng số cạnh:", loaded_graph.number_of_edges())

    print("Số cạnh thiếu trọng số:", missing_weights)

    print("Số cạnh có chiều dài dưới 1 mét:", edge_report["short_edges"])

    print("Số cạnh không hợp lệ:", edge_report["invalid_edges"])

    print("Hệ tọa độ:", loaded_graph.graph.get("crs"))

    print("\nĐường dẫn lưu dữ liệu:", PROCESSED_GRAPH_FILE)

    print("Dung lượng file:", PROCESSED_GRAPH_FILE.stat().st_size, "bytes")

    print("\nKIỂM TRA VÀ LƯU DỮ LIỆU THÀNH CÔNG!")


if __name__ == "__main__":
    main()
