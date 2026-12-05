# Đọc dữ liệu và kiểm tra quy mô đồ thị

from pathlib import Path
from collections import Counter
import networkx as nx
import osmnx as ox


PROJECT_ROOT = Path(__file__).resolve().parents[3]
GRAPH_FILE = (PROJECT_ROOT / "data" / "raw" / "nt_road_network.graphml")

# 1: Đọc dữ liệu
def load_road_network() -> nx.MultiDiGraph:
    if not GRAPH_FILE.exists():
        raise FileNotFoundError(f"GraphML file not found: {GRAPH_FILE}")

    graph = ox.io.load_graphml(filepath=GRAPH_FILE)

    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError("The loaded graph is not a MultiDiGraph")

    return graph

def analyze_basic_info(graph: nx.MultiDiGraph) -> None:
    print("\n========== THÔNG TIN CƠ BẢN VỀ ĐỒ THỊ ==========")

    print("Loại đồ thị:", type(graph).__name__)
    print("Directed:", graph.is_directed())
    print("Multigraph:", graph.is_multigraph())

    print("Number of nodes:", graph.number_of_nodes())
    print("Number of edges:", graph.number_of_edges())

    print("Hệ toạ độ tham chiếu:", graph.graph.get("crs"))

    print("=" * 50)


'''
2: Thành phần liên thông là gì?

Hãy tưởng tượng mạng giao thông có ba khu vực:
- Khu vực A: các con đường nối được với nhau.
- Khu vực B: một nhóm đường khác, không có đường kết nối đến A.
- Khu vực C: một nhóm đường tách biệt hoàn toàn.
Khi đó, đồ thị có ba thành phần liên thông.

Với mạng giao thông có hướng, chúng ta cần phân biệt hai loại:

Liên thông yếu (Weakly Connected Components):

Hai nút thuộc cùng một thành phần nếu có đường kết nối giữa chúng khi bỏ qua hướng của các cạnh.

Liên thông mạnh (Strongly Connected Components):

Hai nút thuộc cùng một thành phần nếu có thể đi từ nút thứ nhất đến nút thứ hai và ngược lại, tuân theo hướng của các cạnh.

Ví dụ, đường một chiều có thể khiến hai nút liên thông yếu nhưng không liên thông mạnh.
'''

def analyze_connectivity(graph: nx.MultiDiGraph) -> None:
    print("\n========== PHÂN TÍCH KẾT NỐI ==========")

    # Thành phần liên thông yếu/ mạnh
    weak_components = list(nx.weakly_connected_components(graph))
    strong_components = list(nx.strongly_connected_components(graph))

    # Đếm số nút trong thành phần
    weak_sizes = sorted([len(component) for component in weak_components], reverse=True)
    strong_sizes = sorted([len(component) for component in strong_components], reverse=True)

    print("Số thành phần liên thông yếu:",
          len(weak_components))

    print("Số thành phần liên thông mạnh:",
          len(strong_components))

    print("\nKích thướt thành phần yếu:", weak_sizes)
    print("Kích thướt thành phần mạnh:", strong_sizes)

    if weak_sizes:
        print("\nThành phần yếu nhất:", weak_sizes[0], "nodes")

    if strong_sizes:
        print("Thành phần mạnh nhất:", strong_sizes[0], "nodes")

    print("=" * 50)

# 3: Phân tích nút đầu cuối và giao lộ
'''
- Nút đầu cuối: Là nút chỉ có một nút hàng xóm trong cấu trúc không hướng. Ví dụ: điểm cuối của một con đường cụt
- Giao lộ theo "street_count": Là nút có ít nhất hai đường phố kết nối theo thuộc tính "street_count"
- Nút phân nhánh: Là nút có ít nhất ba nút hàng xóm khác nhau. Thường tương ứng với điểm đường phân thành nhiều hướng
'''

def analyze_nodes(graph: nx.MultiDiGraph) -> None:
    print("\n========== PHÂN TÍCH NÚT ==========")

    # Chuyển thành đồ thị không hướng
    undirected_graph = graph.to_undirected()

    endpoints = []
    isolated_nodes = []
    intersections = []
    branching_nodes = []
    missing_street_count = 0

    for node, attributes in graph.nodes(data=True):
        neighbors = list(undirected_graph.neighbors(node))
        neighbor_count = len(neighbors)
        
        if neighbor_count == 0:
            isolated_nodes.append(node)
        elif neighbor_count == 1:
            endpoints.append(node)

        street_count = attributes.get("street_count")
        
        if street_count is None:
            missing_street_count += 1
        else:
            try:
                street_count = float(street_count)

                if street_count >= 2:
                    intersections.append(node)
            except (TypeError, ValueError):
                missing_street_count += 1

        if neighbor_count >= 3:
            branching_nodes.append(node)

    print("Tổng số nút:", graph.number_of_nodes())

    print("Điểm cuối:", len(endpoints))
    print("Các nút bị cô lập:", len(isolated_nodes))

    print("Giao lộ (street_count >= 2):",
          len(intersections))

    print("Nút phân nhánh (3+ distinct neighbors):",
          len(branching_nodes))

    print("Nodes without valid street_count:",
          missing_street_count)

    print("\nVí dụ điểm cuối:", endpoints[:10])
    print("Ví dụ giao lộ:", intersections[:10])

    print("=" * 50)

# 4: Thống kê thuộc tính
def analyze_osm_attributes(graph: nx.MultiDiGraph) -> None:
    print("\n========== PHÂN TÍCH THUỘC TÍNH OSM ==========")

    # Đếm thuộc tính của nút và cạnh
    node_attribute_counts = Counter()

    for node_id, attributes in graph.nodes(data=True):
        node_attribute_counts.update(attributes.keys())

    edge_attribute_counts = Counter()

    for u, v, key, attributes in graph.edges(
        keys=True,
        data=True
    ):
        edge_attribute_counts.update(attributes.keys())

    # Hiển thị toàn bộ thuộc tính
    print("\n--- CÁC THUỘC TÍNH NÚT ---")

    print("Các thuộc tính nút khả dụng:")

    for attribute, count in sorted(node_attribute_counts.items()):
        print(f"{attribute}: {count}/{graph.number_of_nodes()} nodes")

    print("\n--- CÁC THUỘC TÍNH CẠNH ---")

    print("Các thuộc tính cạnh khả dụng:")

    for attribute, count in sorted(edge_attribute_counts.items()):
        print(f"{attribute}: {count}/{graph.number_of_edges()} edges")

    # Kiểm tra thuộc tính quan trong của nút và cạnh
    important_node_attributes = ["x", "y", "street_count", "highway", "junction"]

    print("\n--- PHẠM VI THUỘC TÍNH NÚT QUAN TRỌNG ---")

    for attribute in important_node_attributes:
        count = node_attribute_counts.get(attribute, 0)

        print(
            f"{attribute}: "
            f"{count}/{graph.number_of_nodes()}"
        )

    important_edge_attributes = ["osmid", "highway", "length", "name", "oneway", "maxspeed", "lanes", "surface", "bridge", "tunnel", "access"]

    print("\n--- PHẠM VI THUỘC TÍNH CẠNH QUAN TRONG ---")

    for attribute in important_edge_attributes:
        count = edge_attribute_counts.get(attribute, 0)

        print(
            f"{attribute}: "
            f"{count}/{graph.number_of_edges()}"
        )

    # Thông kê các loại đường
    highway_counts = Counter()

    for u, v, key, attributes in graph.edges(keys=True, data=True):
        highway = attributes.get("highway")

        if highway is None:
            continue

        if isinstance(highway, (list, tuple, set)):
            highway_values = highway
        else:
            highway_values = [highway]

        for highway_type in highway_values:
            highway_counts[str(highway_type)] += 1

    print("\n--- HIGHWAY TYPES ---")

    for highway_type, count in highway_counts.most_common(15):
        print(f"{highway_type}: {count}")

    # Hiển thị ví dụ một nút
    print("\n--- SAMPLE NODE ---")

    sample_node_id, sample_node_data = next(iter(graph.nodes(data=True)))

    print("Node ID:", sample_node_id)
    print("Node attributes:", sample_node_data)

    # Hiển thị ví dụ một cạnh
    print("\n--- SAMPLE EDGE ---")

    u, v, key, edge_data = next(iter(graph.edges(keys=True, data=True)))

    print("From node:", u)
    print("To node:", v)
    print("Edge key:", key)
    print("Edge attributes:", edge_data)

    print("=" * 50)

# 5. Tổng hợp
def analyze_graph(graph: nx.MultiDiGraph) -> None:
    analyze_basic_info(graph)
    analyze_connectivity(graph)
    analyze_nodes(graph)
    analyze_osm_attributes(graph)