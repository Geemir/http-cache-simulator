"""Draw vector figures from the characterization and performance CSVs."""

import argparse
import csv
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas


INK = HexColor("#182735")
MUTED = HexColor("#495D6C")
GRID = HexColor("#D5DEE4")
POLICIES = ("fifo", "lru", "lfu", "sieve", "size-gated-sieve")
LABELS = ("FIFO", "LRU", "LFU", "SIEVE", "Size-Gated SIEVE")
COLORS = tuple(map(HexColor, ("#6C7582", "#366B93", "#963F30", "#765389", "#00786E")))
DASHES = ([2, 2], [4, 2], [7, 2], [2, 2, 6, 2], [])
WORKLOADS = ("repetitive", "sequential", "mixed")
CAPACITIES = (100, 500, 1024, 2048, 5120, 10240)


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as source:
        return list(csv.DictReader(source))


def text(c, x, y, words, *, size=9, color=INK, align="left", bold=False):
    c.setFillColor(color)
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    draw = {"left": c.drawString, "right": c.drawRightString, "middle": c.drawCentredString}
    draw[align](x, y, str(words))


def line(c, points, color, dash=(), width=1.35, markers=False):
    c.setStrokeColor(color)
    c.setLineWidth(width)
    c.setDash(list(dash))
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        c.line(x1, y1, x2, y2)
    c.setDash()
    if markers:
        c.setFillColor(color)
        for x, y in points:
            c.circle(x, y, 1.8, fill=1, stroke=0)


def legend(c, labels, colors, dashes, left, y):
    x = left
    for label, color, dash in zip(labels, colors, dashes):
        line(c, [(x, y + 3), (x + 14, y + 3)], color, dash, markers=True)
        text(c, x + 19, y, label, size=8.8)
        x += 40 + c.stringWidth(label, "Helvetica", 8.8)


def popularity_chart(rows, path):
    c = Canvas(str(path), pagesize=(510, 155), invariant=1)
    c.setTitle("Resource popularity in the course traces")
    x0, x1, y0, h = 34, 498, 46, 85
    text(c, x0, 141, "Requests per resource", size=9, bold=True)
    for value in (0, 175, 350, 525, 700):
        y = y0 + value / 700 * h
        line(c, [(x0, y), (x1, y)], GRID, width=0.5)
        text(c, x0 - 6, y - 3, value, align="right", size=8, color=MUTED)
    for rank in (1, 5, 10, 15, 21):
        x = x0 + (rank - 1) / 20 * (x1 - x0)
        text(c, x, 34, rank, align="middle", size=8, color=MUTED)
    colors = (COLORS[4], COLORS[1], COLORS[2])
    dashes = (DASHES[4], DASHES[1], DASHES[2])
    for workload, color, dash in zip(WORKLOADS, colors, dashes):
        points = [(x0 + (int(r["rank"]) - 1) / 20 * (x1 - x0), y0 + int(r["requests"]) / 700 * h)
                  for r in rows if r["workload"] == workload]
        line(c, points, color, dash, markers=True)
    text(c, 266, 21, "Resource rank within workload (most requested first)", align="middle", size=8.5, color=MUTED)
    legend(c, ("Repetitive", "Sequential", "Mixed"), colors, dashes, 126, 5)
    c.save()


def capacity_chart(matrix, path):
    c = Canvas(str(path), pagesize=(510, 159), invariant=1)
    c.setTitle("Request hit rate by cache capacity")
    text(c, 31, 146, "Request hit rate (%)", bold=True)
    for panel, workload in enumerate(WORKLOADS):
        x0, y0, w, h = 31 + panel * 161, 42, 136, 83
        text(c, x0 + w / 2, 132, workload.title(), align="middle", bold=True)
        for value in (0, 25, 50, 75, 100):
            y = y0 + value / 100 * h
            line(c, [(x0, y), (x0 + w, y)], GRID, width=0.5)
            if panel == 0:
                text(c, x0 - 5, y - 3, value, align="right", size=7.5, color=MUTED)
        for i, label in enumerate(("100K", "500K", "1M", "2M", "5M", "10M")):
            text(c, x0 + i * w / 5, 30, label, align="middle", size=7.5, color=MUTED)
        for policy, color, dash in zip(POLICIES, COLORS, DASHES):
            points = [(x0 + i * w / 5, y0 + float(matrix[workload, size, policy, ""]["request_hit_ratio"]) * h)
                      for i, size in enumerate(CAPACITIES)]
            line(c, points, color, dash, markers=True)
    text(c, 260, 18, "Cache capacity (K = KiB, M = MiB)", align="middle", size=8.5, color=MUTED)
    legend(c, LABELS, COLORS, DASHES, 48, 3)
    c.save()


def client_chart(matrix, path):
    c = Canvas(str(path), pagesize=(510, 157), invariant=1)
    c.setTitle("Client latency and hit-rate changes on the mixed trace at 5 MiB")
    panels = [(83, 250, "Mean response (ms)", "mean_response_ms", 1, (-15, -10, -5, 0, 5, 10, 15)),
              (323, 493, "Request hit rate (percentage points)", "request_hit_ratio", 100,
               (-8, -6, -4, -2, 0, 2))]
    clients = [""] + [f"student-{n:02d}" for n in range(1, 7)]
    for x0, x1, title, field, multiplier, ticks in panels:
        text(c, (x0 + x1) / 2, 143, title, align="middle", bold=True)
        def position(value):
            return x0 + (value - ticks[0]) / (ticks[-1] - ticks[0]) * (x1 - x0)
        for tick in ticks:
            x = position(tick)
            line(c, [(x, 23), (x, 132)], MUTED if tick == 0 else GRID, width=0.6)
            text(c, x, 13, tick, align="middle", size=8, color=MUTED)
        for i, client in enumerate(clients):
            y = 122 - i * 15
            if x0 == 83:
                text(c, 70, y - 3, client.replace("student", "Student") or "Overall", align="right",
                     size=9, bold=not client)
            base = float(matrix["mixed", 5120, "lfu", client][field])
            custom = float(matrix["mixed", 5120, "size-gated-sieve", client][field])
            change = (custom - base) * multiplier
            better = change < 0 if multiplier == 1 else change > 0
            color = COLORS[4] if better else COLORS[2]
            line(c, [(position(0), y), (position(change), y)], color, width=2)
            c.setFillColor(color)
            c.circle(position(change), y, 2.55, fill=1, stroke=0)
    c.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("results"))
    args = parser.parse_args()
    matrix = {(r["workload"], int(r["capacity_bytes"]) // 1024, r["policy"], r["client_id"]): r
              for r in read_csv(args.results / "course-matrix.csv")}
    popularity_chart(read_csv(args.results / "course-popularity.csv"), args.results / "course-popularity.pdf")
    capacity_chart(matrix, args.results / "course-capacity.pdf")
    client_chart(matrix, args.results / "course-clients.pdf")


if __name__ == "__main__":
    main()
