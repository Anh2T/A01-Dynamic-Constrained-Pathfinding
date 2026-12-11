from config.paths import PROCESSED_GRAPH_FILE, ROAD_NETWORK_MAP_FILE, ensure_project_directories
from src.route_planner.visualization.graph_plotter import plot_road_network
from src.route_planner.graph.osm_loader import load_graph

def main():
    print("========== TRỰC QUAN HÓA MẠNG GIAO THÔNG ==========")

    # Đảm bảo thư mục tồn tại
    ensure_project_directories()

    # Kiểm tra file dữ liệu đầu vào
    if not PROCESSED_GRAPH_FILE.exists():
        raise FileNotFoundError(f"Không tìm thấy dữ liệu: {PROCESSED_GRAPH_FILE}")

    # Đọc dữ liệu đã tiền xử lý
    print("\nĐang đọc dữ liệu mạng giao thông...")

    graph = load_graph(PROCESSED_GRAPH_FILE)

    print("Đọc dữ liệu thành công.")

    print("Số nút:", graph.number_of_nodes())

    print("Số cạnh:", graph.number_of_edges())

    # Trực quan hóa mạng giao thông
    output_file = plot_road_network(graph=graph,output_file=ROAD_NETWORK_MAP_FILE)

    # Thống kê kết quả
    print("\n========== KẾT QUẢ TRỰC QUAN HÓA ==========")

    print("Tổng số nút:", graph.number_of_nodes())

    print("Tổng số cạnh:", graph.number_of_edges())

    print("Đường dẫn hình ảnh:", output_file)

    print("Dung lượng hình ảnh:", output_file.stat().st_size, "bytes")

    print("\nTRỰC QUAN HÓA THÀNH CÔNG!")


if __name__ == "__main__":
    main()