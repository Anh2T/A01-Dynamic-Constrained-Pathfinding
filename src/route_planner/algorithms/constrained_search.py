# Bộ tìm kiếm đa nhãn duy nhất. Dijkstra sử dụng heuristic bằng 0; A* sử dụng heuristic Haversine
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
from math import inf
from time import perf_counter
from typing import Hashable
import networkx as nx
from .common import build_route_result, estimate_remaining_time_seconds, get_edge_metrics, maximum_speed_mps, validate_search_request
from .route_constraints import RouteConstraints, validate_constraints

_EPSILON = 1e-9

@dataclass
class _SearchLabel:
    node: Hashable
    waypoint_index: int
    total_time_s: float
    total_length_m: float
    parent_id: int | None
    incoming_edge: tuple | None
    active: bool = True

# Cập nhật số điểm trung gian đã hoàn thành tại nút hiện tại
def _advance_waypoints(node: Hashable, waypoint_index: int, waypoints: tuple) -> int:
    while waypoint_index < len(waypoints) and node == waypoints[waypoint_index]:
        waypoint_index += 1

    return waypoint_index

# Kiểm tra candidate có bị một nhãn hiện tại thống trị hay không
def _is_dominated(candidate_time: float, candidate_length: float, existing_labels: list[_SearchLabel]) -> bool:
    for label in existing_labels:
        if not label.active:
            continue

        if label.total_time_s <= candidate_time + _EPSILON and label.total_length_m <= candidate_length + _EPSILON:
            return True
    return False

# Loại các nhãn cũ bị candidate thống trị
def _remove_dominated_labels(candidate_time: float, candidate_length: float, existing_labels: list[_SearchLabel]) -> list[_SearchLabel]:
    remaining = []

    for label in existing_labels:
        if not label.active:
            continue

        candidate_dominates = (candidate_time <= label.total_time_s + _EPSILON and candidate_length <=  label.total_length_m + _EPSILON)

        if candidate_dominates:
            label.active = False
        else:
            remaining.append(label)
    return remaining


# Truy vết đường đi dựa trên chuỗi nhãn cha
def _reconstruct_label_path(labels: list[_SearchLabel], goal_label_id: int) -> tuple[list, list]:
    node_path = []
    edge_path = []
    current_id = goal_label_id

    while current_id is not None:
        label = labels[current_id]
        node_path.append(label.node)

        if label.incoming_edge is not None:
            edge_path.append(label.incoming_edge)

        current_id = label.parent_id

    node_path.reverse()
    edge_path.reverse()

    return node_path, edge_path


"""Tìm đường đa nhãn với ràng buộc cạnh, chiều dài và điểm trung gian.

    algorithm='dijkstra': heuristic bằng 0.
    algorithm='astar': sử dụng cận dưới Haversine.
    """
def constrained_search(graph: nx.MultiDiGraph, source: Hashable, target: Hashable, constraints: RouteConstraints, algorithm: str = "dijkstra"):
    validate_search_request(graph, source, target)
    validate_constraints(graph, constraints)
    
    if not isinstance(algorithm, str):
        raise TypeError("Tên thuật toán phải là chuỗi.")

    algorithm_key = algorithm.strip().lower()
    if algorithm_key not in {"dijkstra", "astar", "a*"}:
        raise ValueError("Thuật toán phải là 'dijkstra' hoặc 'a_star'.")

    use_heuristic = algorithm_key in {"astar", "a*"}
    algorithm_name = "A* có ràng buộc" if use_heuristic else "Dijkstra có ràng buộc"

    started_at = perf_counter()

    waypoints = constraints.required_waypoints
    initial_waypoint_index = _advance_waypoints(source, 0, waypoints)
    max_speed = maximum_speed_mps(graph) if use_heuristic else None

    initial_stops = waypoints[initial_waypoint_index:] + (target,)
    initial_heuristic = (
            estimate_remaining_time_seconds(graph, source, initial_stops, max_speed)
            if use_heuristic else 0.0
        )

    labels = [
        _SearchLabel(
            node=source,
            waypoint_index=initial_waypoint_index,
            total_time_s=0.0,
            total_length_m=0.0,
            parent_id=None,
            incoming_edge=None
        )
    ]

    sequence = count()
    priority_queue = [(initial_heuristic, 0.0, next(sequence), 0)]
    frontiers = {(source, initial_waypoint_index): [0]}
    expanded_nodes_set = set()
    expanded_labels = 0
    goal_label_id = None

    while priority_queue:
        _, queued_time, _, label_id = heappop(priority_queue)
        current_label = labels[label_id]

        if not current_label.active:
            continue
        if queued_time > current_label.total_time_s + _EPSILON:
            continue

        expanded_labels += 1
        expanded_nodes_set.add(current_label.node)
        all_waypoints_visited = (current_label.waypoint_index == len(waypoints))

        if current_label.node == target and all_waypoints_visited:
            goal_label_id = label_id
            break

        current_node = current_label.node

        # Duyệt từng cạnh riêng biệt để không bỏ sót cạnh song song có chiều dài tốt hơn.
        for neighbor, parallel_edges in graph.adj[current_node].items():
            for edge_key in parallel_edges:
                edge = (current_node, neighbor, edge_key)
                if not constraints.is_edge_allowed(edge):
                    continue

                edge_time, edge_length = get_edge_metrics(graph, edge)
                new_time = current_label.total_time_s + edge_time
                new_length = current_label.total_length_m + edge_length

                if constraints.max_length_m is not None and new_length > constraints.max_length_m + _EPSILON:
                    continue

                new_waypoint_index = _advance_waypoints(neighbor, current_label.waypoint_index, waypoints)
                state = (neighbor, new_waypoint_index)
                current_frontier_ids = frontiers.get(state, [])
                current_frontier_labels = [ labels[index] for index in current_frontier_ids]

                if _is_dominated(new_time, new_length, current_frontier_labels):
                    continue

                _remove_dominated_labels(new_time, new_length, current_frontier_labels)

                new_label_id = len(labels)
                new_label = _SearchLabel(
                    node=neighbor,
                    waypoint_index=new_waypoint_index,
                    total_time_s=new_time,
                    total_length_m=new_length,
                    parent_id=label_id,
                    incoming_edge=edge
                )
                labels.append(new_label)

                frontiers[state] = [
                    index for index in current_frontier_ids if labels[index].active
                ] + [new_label_id]

                remaining_stops = waypoints[new_waypoint_index:] + (target, )
                heuristic = (
                    estimate_remaining_time_seconds(
                        graph,
                        neighbor,
                        remaining_stops,
                        max_speed
                    )
                    if use_heuristic else 0.0
                )

                estimated_total = new_time + heuristic
                heappush(
                    priority_queue,
                    (
                        new_time + heuristic,
                        new_time,
                        next(sequence),
                        new_label_id
                    )
                )

    runtime_ms = (perf_counter() - started_at) * 1000

    if goal_label_id is None:
        result = build_route_result(
            graph=graph,
            algorithm=algorithm_name,
            source=source,
            target=target,
            node_path=[],
            edge_path=[],
            expanded_nodes=len(expanded_nodes_set),
            expanded_labels=expanded_labels,
            runtime_ms=runtime_ms
        )
        result.failure_reason = ("Không tồn tại tuyến đường thỏa mãn các ràng buộc đã cung cấp.")
        return result

    node_path, edge_path = _reconstruct_label_path(labels, goal_label_id)

    return build_route_result(
        graph=graph,
        algorithm=algorithm_name,
        source=source,
        target=target,
        node_path=node_path,
        edge_path=edge_path,
        expanded_nodes=len(expanded_nodes_set),
        expanded_labels=expanded_labels,
        runtime_ms=runtime_ms
    )
