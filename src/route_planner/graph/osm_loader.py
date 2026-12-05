from math import isfinite

import osmnx as ox
import networkx as nx

def download_road_network (latitude: float, longitude: float, dist: float = 2000.0) -> nx.MultiDiGraph:
    # 1: Check latitude, longitude and dist
    if not isfinite(latitude) or not -90 <= latitude <= 90:
        raise ValueError("Latitude must be between -90 and 90")

    if not isfinite(longitude) or not -180 <= longitude <= 180:
        raise ValueError("Longitude must be between -180 and 180")

    if not isfinite(dist) or dist <= 0:
            raise ValueError("Distance must be a positive finite number")

    center_point = (latitude, longitude)

    # 2: Download graph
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
         raise RuntimeError(
              "Failed to download road network from OpenStreetMap"
         ) from exc

    # 3: Check download
    if graph.number_of_nodes() == 0:
         raise RuntimeError("The download graph has no nodes")

    if graph.number_of_edges() == 0:
         raise RuntimeError("The download graph has no edges")

    return graph