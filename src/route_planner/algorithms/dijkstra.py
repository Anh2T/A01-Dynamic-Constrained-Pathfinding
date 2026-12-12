from heapq import heappop, heappush
from itertools import count
from math import inf
from time import perf_counter
from typing import Hashable
import networkx as nx
from .common import select_best_parallel_edge, reconstruct_path, build_route_result, validate_search_request
from .route_constraints import RouteConstraints

def dijkstra(graph: nx.MultiDiGraph, source: Hashable, target: Hashable, constraints: RouteConstraints | None = None):
    if constraints is not None:
        from .constrained_search import constrained_search

        return constrained_search(
            graph=graph,
            source=source,
            target=target,
            constraints=constraints,
            algorithm="dijkstra"
        )
    
    start_time = perf_counter()
    validate_search_request(graph, source, target)

    distances = {source: 0.0}
    predecessors = {}
    sequence = count()
    priority_queue = [(0.0, next(sequence), source)]

    expanded_nodes = 0

    while priority_queue:
        curr_dis, _, curr_node = heappop(priority_queue)

        if curr_dis > distances.get(curr_node, inf):
            continue

        expanded_nodes += 1

        if curr_node == target:
            break

        for neigh in graph.successors(curr_node):
            edge_key, _, edge_time = select_best_parallel_edge(graph, curr_node, neigh)

            new_dis = curr_dis + edge_time

            if new_dis < distances.get(neigh, inf):
                distances[neigh] = new_dis
                predecessors[neigh] = (curr_node, edge_key)

                heappush(priority_queue, (new_dis, next(sequence), neigh))

    node_path, edge_path = reconstruct_path(source, target, predecessors)
    
    result = build_route_result(
        graph=graph,
        algorithm="Dijkstra",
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