# Hiển thị và lưu đồ thị đã bổ sung trọng số
from pathlib import Path
import osmnx as ox
from src.route_planner.graph.graph_weights import build_traffic_weights, analyze_weight_results
from config.paths import RAW_GRAPH_FILE, WEIGHTED_GRAPH_FILE, ensure_project_directories


def main():
    print("========== XÂY DỰNG TRỌNG SỐ GIAO THÔNG ==========")

    if not RAW_GRAPH_FILE.exists():
        raise FileExistsError(f"Không tìm thấy dữ liệu: {RAW_GRAPH_FILE}")

    print("\nĐang đọc dữ liệu mạng giao thông...")

    graph = ox.io.load_graphml(filepath=RAW_GRAPH_FILE)

    print("Đọc dữ liệu thành công.")
    print("Số nút:", graph.number_of_nodes())
    print("Số cạnh:", graph.number_of_edges())


    print("\nĐang xây dựng tốc độ và thời gian di chuyển...")
    weighted_graph = build_traffic_weights(graph)
    analyze_weight_results(weighted_graph)

    ensure_project_directories()

    print("\nĐang lưu dữ liệu đã xử lý...")
    ox.io.save_graphml(weighted_graph, filepath=WEIGHTED_GRAPH_FILE)

    print("Lưu dữ liệu thành công.")
    print("Đường dẫn:", WEIGHTED_GRAPH_FILE)


    print("\nĐang kiểm tra dữ liệu sau khi lưu...")
    loaded_graph = ox.io.load_graphml(filepath=WEIGHTED_GRAPH_FILE)

    if loaded_graph.number_of_nodes() != weighted_graph.number_of_nodes():
        raise RuntimeError("Số nút thay đổi sau khi lưu GraphML")

    if loaded_graph.number_of_edges() != weighted_graph.number_of_edges():
        raise RuntimeError("Số cạnh thay đổi sau khi lưu GraphML")


    missing_weights = 0
    for u, v, key, attributes in loaded_graph.edges(keys=True, data=True):
        if attributes.get("speed_kph") is None or attributes.get("travel_time") is None:
            missing_weights += 1

    if missing_weights > 0:
        raise RuntimeError(
            f"Có {missing_weights} cạnh bị thiếu trọng số sau khi lưu."
        )

    print("Kiểm tra dữ liệu thành công.")

    print("Số nút sau khi đọc lại:", loaded_graph.number_of_nodes())
    print("Số cạnh sau khi đọc lại:", loaded_graph.number_of_edges())
    print("Số cạnh có đầy đủ trọng số:", loaded_graph.number_of_edges())

    print("Dung lượng file:", WEIGHTED_GRAPH_FILE.stat().st_size, "bytes")

    print("\nĐÃ HOÀN THÀNH XÂY DỰNG TRỌNG SỐ GIAO THÔNG!")


if __name__ == "__main__":
    main()
