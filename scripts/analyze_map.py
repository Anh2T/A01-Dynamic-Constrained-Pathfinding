# Điều phối quá trình phân tích mạng giao thông
from config.paths import RAW_GRAPH_FILE
from src.route_planner.graph.osm_loader import load_graph
from src.route_planner.graph.graph_analyzer import analyze_graph


def main():
    print("========== PHÂN TÍCH MẠNG GIAO THÔNG ==========")

    graph = load_graph(RAW_GRAPH_FILE)

    print("Đọc dữ liệu mạng giao thông thành công.")

    analyze_graph(graph)

    print("\nHoàn thành phân tích mạng giao thông.")


if __name__ == "__main__":
    main()