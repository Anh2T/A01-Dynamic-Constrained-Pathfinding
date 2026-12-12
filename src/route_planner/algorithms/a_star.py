from heapq import heappush, heappop
from itertools import count
from math import inf
from time import perf_counter
from typing import Hashable
import networkx as nx
from .common import select_best_parallel_edge, reconstruct_path, build_route_result, validate_search_request, estimate_remaining_time_seconds, maximum_speed_mps
from .route_constraints import RouteConstraints
from .route_result import RouteResult

# Thuật toán A*
def a_star(graph: nx.MultiDiGraph, source: Hashable, target: Hashable, constraints: RouteConstraints | None = None) -> RouteResult:
    if constraints is not None:
        from .constrained_search import constrained_search

        return constrained_search(
            graph=graph,
            source=source,
            target=target,
            constraints=constraints,
            algorithm="astar"
        )
    
    start_time = perf_counter()
    validate_search_request(graph, source, target)

    max_speed = maximum_speed_mps(graph)

    g_scores = {source: 0.0}
    predecessors = {}
    sequence = count()
    initial_heuristic = estimate_remaining_time_seconds(graph, source, (target,), max_speed)
    priority_queue = [(initial_heuristic, 0.0, next(sequence), source)]
    expanded_nodes = 0

    while priority_queue:
        _, curr_g, _, curr_node = heappop(priority_queue)

        if curr_g > g_scores.get(curr_node, inf):
            continue

        expanded_nodes += 1

        if curr_node == target:
            break

        for neigh in graph.successors(curr_node):
            edge_key, _, edge_time = select_best_parallel_edge(graph, curr_node, neigh)

            g = curr_g + edge_time

            if g < g_scores.get(neigh, inf):
                g_scores[neigh] = g
                predecessors[neigh] = (curr_node, edge_key)

                h = estimate_remaining_time_seconds(graph, neigh, (target,), max_speed)
                f = g + h
                heappush(priority_queue, (f, g, next(sequence), neigh))

    node_path, edge_path = reconstruct_path(source, target, predecessors)

    result = build_route_result(
        graph=graph,
        algorithm="A*",
        source=source,
        target=target,
        node_path=node_path,
        edge_path=edge_path,
        expanded_nodes=expanded_nodes,
        runtime_ms=0.0
    )

    result.runtime_ms = (perf_counter() - start_time) * 1000

    if not result.found:
        result.failure_reason = "Không tồn tại đường đi từ nút xuất phát đến nút đích."

    return result
