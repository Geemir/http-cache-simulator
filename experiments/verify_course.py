"""Recalculate course matrix metrics from CLI event CSVs and check the archive."""

import argparse
import csv
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from cache_sim.batch import read_plan
from cache_sim.io import iter_requests, load_resources
from cache_sim.policies import POLICY_NAMES


def read_matrix(path: Path) -> dict:
    with path.open(encoding="utf-8", newline="") as stream:
        rows = {}
        for row in csv.DictReader(stream):
            key = (row["workload"], int(row["capacity_bytes"]), row["policy"], row["scope"], row["client_id"])
            if key in rows:
                raise ValueError(f"Duplicate row {key}")
            rows[key] = row
        return rows


def recompute(events: Path, requests: list, resources: dict, capacity: int, hit_latency: float) -> tuple:
    # Each bucket holds requests, hits, requested bytes, hit bytes and response time.
    counts = defaultdict(lambda: [0, 0, 0, 0, 0.0])
    counts[None] = [0, 0, 0, 0, 0.0]
    evictions = oversized = byte_steps = 0
    resident = set()
    with events.open(encoding="utf-8", newline="") as stream:
        for step, (request, row) in enumerate(zip(requests, csv.DictReader(stream), strict=True), 1):
            key = request.resource_id
            resource = resources[key]
            hit = key in resident
            if (int(row["step"]), row["resource_id"], row["client_id"], row["result"]) != (
                step, key, request.client_id, "HIT" if hit else "MISS"
            ):
                raise ValueError(f"Request identity or hit status differs at step {step}")
            response = hit_latency if hit else resource.origin_latency_ms
            if float(row["response_ms"]) != response:
                raise ValueError(f"Latency differs at step {step}")
            victims = json.loads(row["evicted"])
            new_resident = set(json.loads(row["cache_contents_oldest_first"]))
            too_big = resource.size_bytes > capacity
            occupied = sum(resources[item].size_bytes for item in new_resident)
            if (
                set(victims) != resident - new_resident or len(victims) != len(set(victims))
                or new_resident - resident - {key} or occupied != int(row["cache_used_bytes"])
                or occupied > capacity or ((hit or too_big) and new_resident != resident)
            ):
                raise ValueError(f"Cache contents or evictions differ at step {step}")
            resident = new_resident
            evictions += len(victims)
            oversized += too_big
            byte_steps += occupied
            for client in (None, request.client_id):
                bucket = counts[client]
                bucket[0] += 1
                bucket[1] += hit
                bucket[2] += resource.size_bytes
                bucket[3] += resource.size_bytes if hit else 0
                bucket[4] += response
            if int(row["cumulative_hits"]) != counts[None][1] or int(row["cumulative_origin_bytes"]) != (
                counts[None][2] - counts[None][3]
            ):
                raise ValueError(f"Running totals differ at step {step}")
    byte_capacity_steps = capacity * len(requests)
    diagnostics = dict(evictions=evictions, oversized_requests=oversized,
                       average_utilization_ratio=byte_steps / byte_capacity_steps if byte_capacity_steps else 0.0)
    return counts, diagnostics


def verify(plan: Path, matrix: Path) -> None:
    rows = read_matrix(matrix)
    row_count = len(rows)
    inputs, capacities, hit_latency = read_plan(plan, matrix)
    runs = event_count = 0
    with TemporaryDirectory() as directory:
        events = Path(directory) / "events.csv"
        for workload, (resource_file, request_file) in inputs.items():
            resources = load_resources(resource_file)
            requests = list(iter_requests(request_file))
            for capacity in capacities:
                for policy in POLICY_NAMES:
                    subprocess.run([sys.executable, "-m", "cache_sim", "--policy", policy,
                                    "--resources", str(resource_file), "--requests", str(request_file),
                                    "--capacity-bytes", str(capacity), "--hit-latency-ms", str(hit_latency),
                                    "--events-csv", str(events)], stdout=subprocess.DEVNULL, check=True)
                    counts, diagnostics = recompute(events, requests, resources, capacity, hit_latency)
                    for client, (total, hits, size, hit_bytes, latency) in counts.items():
                        key = (workload, capacity, policy, "overall" if client is None else "client", client or "")
                        row = rows.pop(key)
                        if float(row["hit_latency_ms"]) != hit_latency:
                            raise ValueError(f"{key} has an incorrect hit latency")
                        metrics = dict(requests=total, hits=hits, requested_bytes=size, hit_bytes=hit_bytes,
                                       origin_bytes=size - hit_bytes, request_hit_ratio=hits / total if total else 0.0,
                                       byte_hit_ratio=hit_bytes / size if size else 0.0,
                                       mean_response_ms=latency / total if total else 0.0)
                        metrics.update(diagnostics if client is None else dict.fromkeys(diagnostics, ""))
                        for field, expected in metrics.items():
                            actual = type(expected)(row[field])
                            if actual != expected:
                                raise ValueError(f"{key} {field} has {actual!r}, expected {expected!r}")
                    runs += 1
                    event_count += len(requests)
    if rows:
        raise ValueError(f"{len(rows)} unmatched rows")
    print(f"Verified {runs} runs, {event_count:,} events and {row_count} matrix rows.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=Path("experiments/course-plan.json"))
    parser.add_argument("--matrix", type=Path, default=Path("results/course-matrix.csv"))
    args = parser.parse_args()
    verify(args.plan, args.matrix)


if __name__ == "__main__":
    main()
