import argparse
import csv
import json
from contextlib import ExitStack
from dataclasses import asdict
from pathlib import Path

from .diagnostics import CacheDiagnostics
from .io import event_csv_writer, iter_requests, load_resources
from .models import RequestEvent
from .policies import POLICY_NAMES
from .simulator import simulate


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate a shared HTTP cache.")
    parser.add_argument("--resources", type=Path, required=True, help="Resource metadata CSV")
    parser.add_argument("--requests", type=Path, required=True, help="Chronological request CSV")
    parser.add_argument("--capacity-bytes", type=int, default=102_400)
    parser.add_argument("--hit-latency-ms", type=float, default=5.0)
    parser.add_argument("--policy", choices=POLICY_NAMES, default="fifo")
    parser.add_argument("--events-csv", type=Path, help="Write per-request events to this CSV")
    parser.add_argument("--cache-diagnostics", action="store_true",
                        help="Include eviction, oversized-request and utilization totals")
    args = parser.parse_args()

    try:
        resources = load_resources(args.resources)
        diagnostics = CacheDiagnostics(args.capacity_bytes, resources) if args.cache_diagnostics else None
        with ExitStack() as stack:
            observers = []
            if args.events_csv is not None:
                if args.events_csv.resolve() in (args.resources.resolve(), args.requests.resolve()):
                    parser.error("--events-csv must be separate from the input files")
                observers.append(stack.enter_context(event_csv_writer(args.events_csv)))
            if diagnostics is not None:
                observers.append(diagnostics.record)

            def notify(event: RequestEvent) -> None:
                for observer in observers:
                    observer(event)

            result = simulate(
                resources,
                iter_requests(args.requests),
                capacity_bytes=args.capacity_bytes,
                hit_latency_ms=args.hit_latency_ms,
                policy=args.policy,
                on_event=notify if observers else None,
            )
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))

    summary = asdict(result)
    if diagnostics is not None:
        summary["cache_diagnostics"] = diagnostics.summary()
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
