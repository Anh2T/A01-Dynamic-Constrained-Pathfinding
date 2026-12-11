from pathlib import Path
import networkx as nx
import osmnx as ox
import matplotlib.pyplot as plt
from config.settings import GRAPH_FIGSIZE, GRAPH_BACKGROUND_COLOR, GRAPH_NODE_COLOR, GRAPH_NODE_SIZE, GRAPH_EDGE_COLOR, GRAPH_EDGE_WIDTH, GRAPH_EDGE_ALPHA, GRAPH_DPI

# 1. PLOT ROAD NETWORK

def plot_road_network(graph: nx.MultiDiGraph, output_file: Path) -> Path:
     # Kiểm tra kiểu đồ thị
    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError("Đồ thị đầu vào phải có kiểu MultiDiGraph.")

    # Kiểm tra dữ liệu
    if graph.number_of_nodes() == 0:
        raise ValueError("Đồ thị không có nút.")

    if graph.number_of_edges() == 0:
        raise ValueError("Đồ thị không có cạnh.")

    # Tạo thư mục lưu ảnh nếu chưa tồn tại
    output_file = Path(output_file)

    output_file.parent.mkdir(parents=True,exist_ok=True)

    print("\nĐang trực quan hóa mạng giao thông...")

    # Vẽ đồ thị bằng OSMnx
    fig, ax = ox.plot_graph(
        graph,
        figsize=GRAPH_FIGSIZE,
        bgcolor=GRAPH_BACKGROUND_COLOR,
        node_color=GRAPH_NODE_COLOR, node_size=GRAPH_NODE_SIZE, node_alpha=0.9,
        edge_color=GRAPH_EDGE_COLOR, edge_linewidth=GRAPH_EDGE_WIDTH, edge_alpha=GRAPH_EDGE_ALPHA,
        show=False, close=False
    )

    # Thêm tiêu đề bản đồ
    ax.set_title("MẠNG LƯỚI GIAO THÔNG NHA TRANG", fontsize=16, pad=16)

    # Lưu hình ảnh
    fig.savefig(output_file, dpi=GRAPH_DPI, bbox_inches="tight")

    print("Đã lưu bản đồ thành công")

    plt.show()
    plt.close(fig)

    return output_file