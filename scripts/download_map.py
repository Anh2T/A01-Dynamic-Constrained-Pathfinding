from pathlib import Path
import osmnx as ox
from src.route_planner.graph.osm_loader import download_road_network
from config.paths import RAW_GRAPH_FILE, ensure_project_directories
from config.settings import MAP_CENTER, MAP_DOWNLOAD_DISTANCE_M


def main():
    print("Đang tải dữ liệu mạng giao thông...")

    graph = download_road_network(
        latitude=MAP_CENTER[0],
        longitude=MAP_CENTER[1],
        dist=MAP_DOWNLOAD_DISTANCE_M
    )

    print("Tải dữ liệu thành công!")
    print("Số nút:", graph.number_of_nodes())
    print("Số cạnh:", graph.number_of_edges())
    print("Hệ toạ độ:", graph.graph.get("crs"))


    # Tạo thư mục tự động
    ensure_project_directories()

    # Lưu
    ox.io.save_graphml(graph, filepath=RAW_GRAPH_FILE)
    print("Đã lưu đồ thị thành công!")
    print("File:", RAW_GRAPH_FILE)

    
    # Load saved graph
    loaded_graph = ox.io.load_graphml(filepath=RAW_GRAPH_FILE)

    print("\nGraph loaded successfully!")
    print("Loaded nodes:", loaded_graph.number_of_nodes())
    print("Loaded edges:", loaded_graph.number_of_edges())

    # Verify graph data
    assert graph.number_of_nodes() == loaded_graph.number_of_nodes()
    assert graph.number_of_edges() == loaded_graph.number_of_edges()

    print("\nGraph verification passed!")

if __name__ == "__main__":
    main()