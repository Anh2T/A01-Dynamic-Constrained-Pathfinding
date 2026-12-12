"""Thực nghiệm so sánh Dijkstra và A* trên dữ liệu mạng đường Nha Trang.

Chạy từ thư mục gốc dự án:
    python -m experiments.run_routing_benchmark --pairs 10 --repeats 15 --seed 42

Kết quả được lưu trong outputs/tables và outputs/figures.
"""

import argparse
import csv
import json
import random
import statistics
from collections import defaultdict
from datetime import datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import matplotlib.pyplot as plt
import networkx as nx
from config.paths import FIGURES_DIR, PROCESSED_GRAPH_FILE, TABLES_DIR, ensure_project_directories
from config.settings import MAX_SPEED_KPH
from src.route_planner.algorithms.common import haversine_distance_m
from src.route_planner.algorithms.route_constraints import RouteConstraints
from src.route_planner.graph.osm_loader import load_graph
from src.route_planner.graph.traffic_updater import TrafficNetworkState
from src.route_planner.services.route_service import find_route

SCENARIOS = ("Mạng cơ sở", "Ùn tắc mô phỏng", "Có ràng buộc")
ALGORITHMS = (("Dijkstra", "dijkstra"), ("A*", "astar"))
DETAIL_FILE = TABLES_DIR / "routing_benchmark_details.csv"
SUMMARY_FILE = TABLES_DIR / "routing_benchmark_summary.csv"
COMPARISON_FILE = TABLES_DIR / "routing_benchmark_comparison.csv"
METADATA_FILE = TABLES_DIR / "routing_benchmark_metadata.json"
RUNTIME_FIGURE = FIGURES_DIR / "routing_runtime_comparison.png"
EXPANSION_FIGURE = FIGURES_DIR / "routing_expansion_comparison.png"

def ensure(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)

def installed_version(package_name: str) -> str:
    try:
        return version(package_name)
    except PackageNotFoundError:
        return "Không xác định"

# Chọn cặp nút có hướng, cách nhau đủ xa trong SCC lớn nhất
def select_benchmark_pairs(graph: nx.MultiDiGraph, pair_count: int, seed: int, minimum_distance_m: float = 500.0) -> tuple[list[tuple], int]:
    
    components = list(nx.strongly_connected_components(graph))
    if not components:
        raise ValueError("Đồ thị không có thành phần liên thông mạnh")

    largest_component = max(components, key=len)
    nodes = sorted(largest_component, key=str)
    if len(nodes) < 2:
        raise ValueError("Không đủ nút để tạo cặp kiểm thử")

    rng = random.Random(seed)
    selected_pairs = []
    used_unordered_pairs = set()
    attempts = 0
    maximum_attempts = max(10_000, pair_count * 2_000)

    while len(selected_pairs) < pair_count and attempts < maximum_attempts:
        attempts += 1
        source, target = rng.sample(nodes, 2)
        unordered_pair = frozenset((source, target))
        if unordered_pair in used_unordered_pairs:
            continue

        source_data = graph.nodes[source]
        target_data = graph.nodes[target]
        try:
            src_lat = float(source_data["y"])
            src_lon = float(source_data["x"])
            tgt_lat = float(target_data["y"])
            tgt_lon = float(target_data["x"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Nút dùng cho thực nghiệm thiếu toạ độ GPS hợp lệ") from exc

        dis_m = haversine_distance_m(src_lat, src_lon, tgt_lat, tgt_lon)
        if dis_m < minimum_distance_m:
            continue

        used_unordered_pairs.add(unordered_pair)
        selected_pairs.append((source, target))

    if len(selected_pairs) < pair_count:
        raise RuntimeError(f"Chỉ chọn được {len(selected_pairs)}/{pair_count} cặp nút. Hãy giảm --pair hoặc minimum_distance_m")

    return selected_pairs, len(largest_component)


# Tạo ba dữ liệu đầu vào thực nghiệm mà không sửa đồ thị gốc
def build_scenarios(graph: nx.MultiDiGraph, baseline_result):

    dynamic_state = TrafficNetworkState(graph, scenario_name="Thực nghiệm ùn tắc mô phổng")
    dynamic_state.increase_travel_time(edge=baseline_result.edge_path[0], factor=1.5)

    middle_index = len(baseline_result.node_path) // 2
    waypoint = baseline_result.node_path[middle_index]
    constraints = RouteConstraints(
        max_length_m=baseline_result.total_distance_m * 1.5,
        required_waypoints=(waypoint,)
    )

    return (
        ("Mạng cơ sở", graph, None),
        ("Ùn tắc mô phỏng", dynamic_state.graph, None),
        ("Có ràng buộc", graph, constraints)
    )


# Đo hai thuật toán trên ba kịch bản của cùng một cặp nút
def run_pair_experiment(pair_id: int, source, target, graph: nx.MultiDiGraph, repeat_count: int) -> list[dict]:

    baseline_result = find_route(graph=graph, source=source, target=target, algorithm="dijkstra")
    ensure(
        baseline_result.found and baseline_result.edge_path,
        f"Không tạo được tuyến cơ sở cho cặp kiểm thử {pair_id}"
    )
    ensure(
        len(baseline_result.node_path) >= 3,
        f"Tuyến cơ sở của cặp {pair_id} quá ngắn để tạo điểm trung gian.",
    )

    scenario_inputs = build_scenarios(graph, baseline_result)
    records = []

    for scenario_name, scenario_graph, constraints in scenario_inputs:
        warmup_results = {}
        for algorithm_label, algorithm_key in ALGORITHMS:
            result = find_route(
                graph=scenario_graph,
                source=source,
                target=target,
                algorithm=algorithm_key,
                constraints=constraints
            )
            ensure(result.found, f"{algorithm_label} không tìm được đường trong kịch bản {scenario_name}")
            warmup_results[algorithm_label] = result.total_time_s

        ensure(
            abs(warmup_results["Dijkstra"] - warmup_results["A*"]) <= 1e-6,
            f"Hai thuật toán không cùng chi phí trong kịch bản {scenario_name}"
        )

        for repetition in range(1, repeat_count + 1):
            algorithm_for_this_run = (ALGORITHMS if repetition % 2 else tuple(reversed(ALGORITHMS)))
            run_costs = {}

            for algorithm_label, algorithm_key in algorithm_for_this_run:
                result = find_route(
                    graph=scenario_graph,
                    source=source,
                    target=target,
                    algorithm=algorithm_key,
                    constraints=constraints
                )
                ensure(
                    result.found,
                    f"{algorithm_label} thất bại ở {scenario_name}, cặp {pair_id}, lần lặp {repetition}"
                )
                run_costs[algorithm_label] = result.total_time_s

                records.append(
                    {
                        "kịch_bản": scenario_name,
                        "mã_cặp": pair_id,
                        "nút_xuất_phát": source,
                        "nút_đích": target,
                        "lần_lặp": repetition,
                        "thuật_toán": algorithm_label,
                        "tổng_thời_gian_giây": result.total_time_s,
                        "chiều_dài_mét": result.total_distance_m,
                        "nút_vật_lý_mở_rộng": result.expanded_nodes,
                        "nhãn_mở_rộng": result.expanded_labels,
                        "thời_gian_thực_thi_ms": result.runtime_ms
                    }
                )

            ensure(
                abs(run_costs["Dijkstra"] - run_costs["A*"]) <= 1e-6,
                f"Chi phí hai thuật toán khác nhau ở {scenario_name}, cặp {pair_id}, lần lặp {repetition}"
            )

    return records


# Tổng hợp trung vị/trung bình theo kịch bản và thuật toán
def summarize_results(records: list[dict]) -> tuple[list[dict], list[dict]]:

    grouped = defaultdict(list)
    for record in records:
        grouped[(record["kịch_bản"], record["thuật_toán"])].append(record)

    summary = []
    for scenario_name in SCENARIOS:
        for algorithm_label, _ in ALGORITHMS:
            values = grouped[(scenario_name, algorithm_label)]
            summary.append(
                {
                    "kịch_bản": scenario_name,
                    "thuật_toán": algorithm_label,
                    "số_mẫu": len(values),
                    "trung_vị_thời_gian_ms": statistics.median(item["thời_gian_thực_thi_ms"] for item in values),
                    "trung_bình_thời_gian_ms": statistics.fmean(item["thời_gian_thực_thi_ms"] for item in values),
                    "trung_vị_nút_mở_rộng": statistics.median(item["nút_vật_lý_mở_rộng"] for item in values),
                    "trung_vị_nhãn_mở_rộng": statistics.median(item["nhãn_mở_rộng"] for item in values)
                }
            )

    comparison = []
    for scenario_name in SCENARIOS:
        dijkstra_summary = next(
            row for row in summary
            if row["kịch_bản"] == scenario_name and row["thuật_toán"] == "Dijkstra"
        )
        a_star_summary = next(
            row for row in summary
            if row["kịch_bản"] == scenario_name and row["thuật_toán"] == "A*"
        )

        dijkstra_runtime = dijkstra_summary["trung_vị_thời_gian_ms"]
        a_star_runtime = a_star_summary["trung_vị_thời_gian_ms"]
        dijkstra_labels = dijkstra_summary["trung_vị_nhãn_mở_rộng"]
        a_star_labels = a_star_summary["trung_vị_nhãn_mở_rộng"]

        comparison.append(
            {
                "kịch_bản": scenario_name,
                "A*_thay_đổi_thời_gian_phần_trăm": (
                    (a_star_runtime / dijkstra_runtime - 1.0) * 100.0
                    if dijkstra_runtime > 0
                    else 0.0
                ),
                "A*_giảm_nhãn_mở_rộng_phần_trăm": (
                    (dijkstra_labels - a_star_labels) / dijkstra_labels * 100.0
                    if dijkstra_labels > 0
                    else 0.0
                ),
            }
        )

    return summary, comparison

def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError(f"Không có dữ liệu để lưu: {path}")

    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def save_comparison_figures(summary: list[dict]) -> None:
    scenario_positions = list(range(len(SCENARIOS)))
    width = 0.36

    metric_settings = (
        (
            "trung_vị_thời_gian_ms",
            "Thời gian thực thi trung vị (ms)",
            "So sánh thời gian thực thi Dijkstra và A*",
            RUNTIME_FIGURE,
        ),
        (
             "trung_vị_nhãn_mở_rộng",
            "Số nhãn được mở rộng trung vị",
            "So sánh số nhãn mở rộng Dijkstra và A*",
            EXPANSION_FIGURE,
        )
    )

    for metric_key, y_label, title, output_path in metric_settings:
        dijkstra_values = []
        a_star_values = []
        for scenario_name in SCENARIOS:
            dijkstra_values.append(
                next(
                    row[metric_key]
                    for row in summary
                    if row["kịch_bản"] == scenario_name
                    and row["thuật_toán"] == "Dijkstra"
                )
            )
            a_star_values.append(
                next(
                    row[metric_key]
                    for row in summary
                    if row["kịch_bản"] == scenario_name
                    and row["thuật_toán"] == "A*"
                )
            )

        figure, axis = plt.subplots(figsize=(10, 6))
        axis.bar(
            [position - width / 2 for position in scenario_positions],
            dijkstra_values,
            width,
            label="Dijkstra",
        )
        axis.bar(
            [position + width / 2 for position in scenario_positions],
            a_star_values,
            width,
            label="A*",
        )
        axis.set_xticks(scenario_positions)
        axis.set_xticklabels(SCENARIOS)
        axis.set_ylabel(y_label)
        axis.set_title(title)
        axis.legend()
        axis.grid(axis="y", linestyle="--", alpha=0.35)
        figure.tight_layout()
        figure.savefig(output_path, dpi=300, bbox_inches="tight")
        plt.close(figure)

def main() -> None:
    parser = argparse.ArgumentParser(description="Thực nghiệm so sánh Dijkstra và A* trên mạng giao thông Nha Trang")
    parser.add_argument("--pairs", type=int, default=10, help="Số cặp nút kiểm thử.")
    parser.add_argument("--repeats", type=int, default=15, help="Số lần lặp cho mỗi kịch bản.")
    parser.add_argument("--seed", type=int, default=42, help="Seed chọn cặp nút.")
    args = parser.parse_args()

    if args.pairs < 1 or args.repeats < 1:
        raise ValueError("--pairs và --repeats phải là số nguyên dương.")

    ensure_project_directories()
    print("========== THỰC NGHIỆM SO SÁNH DIJKSTRA VÀ A* ==========")

    graph = load_graph(PROCESSED_GRAPH_FILE)
    print("Đã tải dữ liệu mạng giao thông.")
    print("Số nút:", graph.number_of_nodes())
    print("Số cạnh:", graph.number_of_edges())

    pairs, largest_scc_size = select_benchmark_pairs(graph, pair_count=args.pairs, seed=args.seed)
    print("Số nút trong thành phần liên thông mạnh lớn nhất:", largest_scc_size)
    print("Số cặp kiểm thử:", len(pairs))
    print("Số lần lặp mỗi thuật toán/kịch bản:", args.repeats)

    all_records = []
    for pair_id, (source, target) in enumerate(pairs, start=1):
        print(f"\nĐang thực nghiệm cặp {pair_id}/{len(pairs)}: {source} -> {target}")
        all_records.extend(
            run_pair_experiment(
                pair_id=pair_id,
                source=source,
                target=target,
                graph=graph,
                repeat_count=args.repeats
            )
        )

    summary, comparison = summarize_results(all_records)
    write_csv(DETAIL_FILE, all_records)
    write_csv(SUMMARY_FILE, summary)
    write_csv(COMPARISON_FILE, comparison)
    save_comparison_figures(summary)

    metadata = {
        "thoi_diem_thuc_nghiem": datetime.now().astimezone().isoformat(timespec="seconds"),
        "tep_du_lieu": PROCESSED_GRAPH_FILE.name,
        "so_nut": graph.number_of_nodes(),
        "so_canh": graph.number_of_edges(),
        "so_nut_scc_lon_nhat": largest_scc_size,
        "so_cap_nut": args.pairs,
        "so_lan_lap": args.repeats,
        "seed": args.seed,
        "nguong_khoang_cach_m": 500.0,
        "toc_do_toi_da_km_h": MAX_SPEED_KPH,
        "phien_ban_python": __import__("platform").python_version(),
        "phien_ban_networkx": installed_version("networkx"),
        "phien_ban_osmnx": installed_version("osmnx"),
        "so_mau_ket_qua": len(all_records),
    }

    METADATA_FILE.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    
    print("\n========== TỔNG HỢP KẾT QUẢ ==========")
    for row in summary:
        print(
            f"{row['kịch_bản']} | {row['thuật_toán']} | "
            f"Trung vị: {row['trung_vị_thời_gian_ms']:.4f} ms | "
            f"Nhãn mở rộng: {row['trung_vị_nhãn_mở_rộng']}"
        )

    print("\n========== SO SÁNH A* VỚI DIJKSTRA ==========")
    for row in comparison:
        print(
            f"{row['kịch_bản']} | "
            f"Thay đổi thời gian: {row['A*_thay_đổi_thời_gian_phần_trăm']:.2f}% | "
            f"Giảm nhãn mở rộng: {row['A*_giảm_nhãn_mở_rộng_phần_trăm']:.2f}%"
        )

    print("\nĐã lưu kết quả chi tiết:", DETAIL_FILE)
    print("Đã lưu bảng tổng hợp:", SUMMARY_FILE)
    print("Đã lưu bảng so sánh:", COMPARISON_FILE)
    print("Đã lưu thông tin môi trường:", METADATA_FILE)
    print("Đã lưu biểu đồ thời gian:", RUNTIME_FIGURE)
    print("Đã lưu biểu đồ số nhãn mở rộng:", EXPANSION_FIGURE)
    print("\nHoàn thành thực nghiệm thuật toán.")


if __name__ == "__main__":
    main()
