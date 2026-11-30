"""Render Ryan's comparison from Daniel's batch CSV. Run from the repository root."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


RESULTS = Path("results")
POLICIES = ("fifo", "lru", "lfu", "sieve", "size-gated-sieve")
LABELS = ("FIFO", "LRU", "LFU", "SIEVE", "Size-Gated SIEVE")
CAPACITIES = (64, 100, 256, 512)


def main():
    with (RESULTS / "size-gated-sieve.csv").open(newline="", encoding="utf-8") as stream:
        rows = {
            (row["workload"], row["client_id"], row["policy"], int(row["capacity_bytes"]) // 1024): row
            for row in csv.DictReader(stream)
        }

    fig, axes = plt.subplots(1, 3, figsize=(11, 3.7), layout="constrained", sharey=True)
    for ax, workload in zip(axes, ("repetitive", "sequential", "mixed")):
        values = [
            [100 * float(rows[workload, "", policy, size]["request_hit_ratio"]) for size in CAPACITIES]
            for policy in POLICIES
        ]
        ax.imshow(values, cmap="Blues", vmin=0, vmax=100, aspect="auto")
        ax.set(title=workload.capitalize(), xlabel="Capacity (KiB)")
        ax.set_xticks(range(len(CAPACITIES)), CAPACITIES)
        ax.set_yticks(range(len(LABELS)), LABELS)
        for y, series in enumerate(values):
            for x, value in enumerate(series):
                ax.text(x, y, f"{value:.1f}", ha="center", va="center",
                        color="white" if value > 55 else "black")
    fig.suptitle("Request hit rate (%) across the three workloads")
    fig.savefig(RESULTS / "sieve-hit-rates.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 4, figsize=(11, 3.5), layout="constrained", sharey=True)
    for ax, client in zip(axes, ("", "repetitive", "unpredictable", "media")):
        times = [float(rows["mixed", client, policy, 100]["mean_response_ms"]) for policy in POLICIES]
        bars = ax.barh(LABELS, times, color=["#738493"] * 4 + ["#176657"])
        ax.bar_label(bars, fmt="%.1f", padding=2, fontsize=8)
        ax.set(xlim=(0, 650), xlabel="Mean response (ms)", title=client.capitalize() or "Overall")
    axes[0].invert_yaxis()
    fig.suptitle("Mixed workload at 100 KiB")
    fig.savefig(RESULTS / "sieve-client-latency.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
