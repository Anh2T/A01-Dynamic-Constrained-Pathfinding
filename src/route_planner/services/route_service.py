# Điều phối thuật toán và kết nối các thành phần
from typing import Hashable
import networkx as nx
from src.route_planner.algorithms.dijkstra import dijkstra
from src.route_planner.algorithms.a_star import a_star
from src.route_planner.algorithms.route_constraints import RouteConstraints
from src.route_planner.algorithms.route_result import RouteResult

_ALGORITHM_FUNCTIONS = {"dijkstra": dijkstra, "astar": a_star}


def find_route(
        graph: nx.MultiDiGraph,
        source: Hashable,
        target: Hashable,
        algorithm: str = "dijkstra",
        constraints: RouteConstraints | None = None 
) -> RouteResult:
    
    if not isinstance(algorithm, str):
        raise TypeError("Tên thuật toán phải là chuỗi.")

    algorithm_key = algorithm.strip().lower()
    if algorithm_key == "a*":
        algorithm_key = "astar"

    search_function = _ALGORITHM_FUNCTIONS.get(algorithm_key)
    if search_function is None:
        raise ValueError("Thuật toán không hỗ trợ. Vui lòng chọn Dijkstra hoặc A*")

    return search_function(
        graph=graph,
        source=source,
        target=target,
        constraints=constraints
    )