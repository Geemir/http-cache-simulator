"""Summarize the course traces, request popularity and oversized requests."""

import argparse
import csv
from collections import Counter
from pathlib import Path

from cache_sim.batch import read_plan
from cache_sim.io import iter_requests, load_resources


def characterize(plan: Path, output: Path) -> None:
    inputs, capacities, _ = read_plan(plan, output / "course-workloads.csv")
    output.mkdir(parents=True, exist_ok=True)
    with (
        (output / "course-workloads.csv").open("w", encoding="utf-8", newline="") as summary,
        (output / "course-popularity.csv").open("w", encoding="utf-8", newline="") as popularity,
    ):
        summary_writer = csv.writer(summary, lineterminator="\n")
        popularity_writer = csv.writer(popularity, lineterminator="\n")
        summary_writer.writerow(("workload", "requests", "distinct_resources", "clients",
                                 "requested_bytes", "capacity_bytes", "oversized_requests"))
        popularity_writer.writerow(("workload", "rank", "resource_id", "requests",
                                    "resource_bytes", "requested_bytes"))
        for workload, (resource_path, request_path) in inputs.items():
            resources = load_resources(resource_path)
            requests = list(iter_requests(request_path))
            counts = Counter(request.resource_id for request in requests)
            clients = {request.client_id for request in requests}
            sizes = {key: resources[key].size_bytes for key in counts}
            volume = sum(counts[key] * sizes[key] for key in counts)
            for capacity in capacities:
                oversized = sum(count for key, count in counts.items() if sizes[key] > capacity)
                summary_writer.writerow((workload, len(requests), len(counts), len(clients),
                                         volume, capacity, oversized))
            for rank, (key, count) in enumerate(sorted(counts.items(), key=lambda item: (-item[1], item[0])), 1):
                popularity_writer.writerow((workload, rank, key, count, sizes[key], count * sizes[key]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=Path("experiments/course-plan.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    args = parser.parse_args()
    characterize(args.plan, args.output_dir)


if __name__ == "__main__":
    main()
