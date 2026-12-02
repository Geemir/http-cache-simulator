import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class CacheDiagnosticsTests(unittest.TestCase):
    def test_cli_and_matrix_report_shared_cache_diagnostics(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            resources = ROOT / "examples/resources.csv"
            requests = ROOT / "examples/requests.csv"
            events = root / "events.csv"
            summary = json.loads(subprocess.check_output([
                sys.executable, "-m", "cache_sim", "--resources", str(resources),
                "--requests", str(requests), "--capacity-bytes", "10", "--policy", "fifo",
                "--events-csv", str(events), "--cache-diagnostics",
            ], cwd=ROOT))
            with events.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            # Occupancy after the seven requests is 4, 10, 10, 10, 10, 10, 10 bytes.
            self.assertEqual([int(row["cache_used_bytes"]) for row in rows], [4, 10, 10, 10, 10, 10, 10])
            expected = {"evictions": 3, "oversized_requests": 1, "average_utilization_ratio": 64 / 70}
            self.assertEqual(summary["cache_diagnostics"], expected)

            plan = root / "plan.json"
            plan.write_text(json.dumps({
                "capacities_bytes": [10, 0],
                "workloads": {"demo": {"resources": str(resources), "requests": str(requests)}},
            }), encoding="utf-8")
            output = root / "results.csv"
            subprocess.run([sys.executable, "-m", "cache_sim.batch", "--plan", str(plan),
                            "--output", str(output), "--cache-diagnostics"], cwd=ROOT, check=True)
            with output.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            fifo = {(row["capacity_bytes"], row["scope"], row["client_id"]): row
                    for row in rows if row["policy"] == "fifo"}
            for field, value in expected.items():
                self.assertEqual(fifo["10", "overall", ""][field], str(value))
                self.assertEqual(fifo["10", "client", "p"][field], "")
            empty_cache = fifo["0", "overall", ""]
            self.assertEqual(empty_cache["evictions"], "0")
            self.assertEqual(empty_cache["oversized_requests"], "7")
            self.assertEqual(empty_cache["average_utilization_ratio"], "0.0")
