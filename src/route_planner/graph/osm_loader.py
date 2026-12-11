# Tải và đọc dữ liệu mạng giao thông
from math import isfinite
import osmnx as ox
import networkx as nx
from pathlib import Path

# 1. TẢI MẠNG GIAO THÔNG TỪ OPEN_STREET_MAP
def download_road_network (latitude: float, longitude: float, dist: float = 2000.0) -> nx.MultiDiGraph:
    
    # Kiểm tra toạ độ
    if not isfinite(latitude) or not -90 <= latitude <= 90:
        raise ValueError("Latitude must be between -90 and 90")

    if not isfinite(longitude) or not -180 <= longitude <= 180:
        raise ValueError("Longitude must be between -180 and 180")

    if not isfinite(dist) or dist <= 0:
            raise ValueError("Distance must be a positive finite number")

    center_point = (latitude, longitude)

    # Tải mạng giao thông
    try:
         graph = ox.graph.graph_from_point(
              center_point=center_point,
              dist=dist,
              dist_type="bbox",
              network_type="drive",
              simplify=True,
              retain_all=True,
              truncate_by_edge=True
         )
    except Exception as exc:
         raise RuntimeError("Không thể tải dữ liệu mạng giao thông từ OpenStreetMap") from exc

    if graph.number_of_nodes() == 0:
         raise RuntimeError("Đồ thị tải về không có nút")

    if graph.number_of_edges() == 0:
         raise RuntimeError("Đồ thị tải về không có cạnh")

    return graph

# 2. ĐỌC ĐỒ THỊ GRAPHML
def load_graph(file_path: Path, expected_type: type = nx.MultiDiGraph) -> nx.MultiDiGraph:
     file_path = Path(file_path)

     if not file_path.exists():
          raise FileExistsError(f"Không tìm thấy file đồ thị: {file_path}")

     graph = ox.load_graphml(filepath=file_path)

     if not isinstance(graph, expected_type):
          raise TypeError(
               f"Kiểu đồ thị không hợp lệ."
               f"Yêu cầu: {expected_type.__name__}, "
               f"thực tế: {type(graph).__name__}"
          )

     if graph.number_of_nodes() == 0:
          raise ValueError("Đồ thị không có nút")

     if graph.number_of_edges() == 0:
               raise ValueError("Đồ thị không có cạnh")

     return graph