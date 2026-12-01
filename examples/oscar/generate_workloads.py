"""Generate the three synthetic workloads for the shared HTTP cache project."""

import argparse
import csv
import random
from pathlib import Path


KIB = 1024
SEED = 20261119
HOT = (
    ("hot_01", 12, 70),
    ("hot_02", 18, 180),
    ("hot_03", 28, 95),
    ("hot_04", 40, 230),
)
SMALL_PROFILES = (
    (8, 45), (16, 75), (24, 130), (40, 90),
    (64, 210), (96, 175), (144, 330), (224, 485),
)
MEDIA_PROFILES = ((80, 240), (140, 410), (220, 620), (360, 900))


def repetitive():
    motif = (0, 1, 0, 2, 0, 1, 3, 0, 2, 1)
    clients = ("repeat-a", "repeat-b")
    requests = [
        (clients[(round_number + position) % 2], HOT[hot_index][0])
        for round_number in range(24)
        for position, hot_index in enumerate(motif)
    ]
    return HOT, requests


def sequential():
    clients = ("scan-a", "scan-b")
    resources = [
        (f"scan_{index + 1:03d}", *SMALL_PROFILES[index % len(SMALL_PROFILES)])
        for index in range(240)
    ]
    requests = [
        (clients[(index + index // len(SMALL_PROFILES)) % 2], resource_id)
        for index, (resource_id, _, _) in enumerate(resources)
    ]
    return resources, requests


def mixed():
    hot_resources = (
        ("shared_home", 12, 70),
        ("phase_a_primary", 18, 180),
        ("phase_a_secondary", 28, 95),
        ("phase_b_primary", 32, 240),
        ("phase_b_secondary", 40, 135),
    )
    media_resources = [
        (f"media_{index + 1:02d}", *MEDIA_PROFILES[index % len(MEDIA_PROFILES)])
        for index in range(40)
    ]
    browse_resources = [
        (f"browse_{index + 1:02d}", *SMALL_PROFILES[index % 5])
        for index in range(60)
    ]
    browse_ids = [resource_id for resource_id, _, _ in browse_resources]
    random.Random(SEED).shuffle(browse_ids)
    browse_ids = iter(browse_ids)

    requests = []
    for block, (media_id, _, _) in enumerate(media_resources):
        phase = "a" if block < 20 else "b"
        primary = f"phase_{phase}_primary"
        secondary = f"phase_{phase}_secondary"
        if block % 2 == 0:
            repeat_first, repeat_second, repeat_third = "shared_home", primary, secondary
        else:
            repeat_first, repeat_second, repeat_third = primary, "shared_home", primary

        browse_first = next(browse_ids)
        if block % 4 == 0:
            browse_second = "shared_home"
        elif block % 4 == 1:
            browse_second = primary
        else:
            browse_second = next(browse_ids)

        requests.extend((
            ("repetitive", repeat_first),
            ("unpredictable", browse_first),
            ("media", media_id),
            ("repetitive", repeat_second),
            ("unpredictable", browse_second),
            ("repetitive", repeat_third),
        ))

    return [*hot_resources, *media_resources, *browse_resources], requests


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir", type=Path, default=Path(__file__).resolve().parent / "workloads",
        help="Directory for the three workload folders",
    )
    args = parser.parse_args()

    for generate in (repetitive, sequential, mixed):
        resources, requests = generate()
        folder = args.output_dir / generate.__name__
        folder.mkdir(parents=True, exist_ok=True)
        write_csv(
            folder / "resources.csv", ("resource_id", "size_bytes", "origin_latency_ms"),
            ((resource_id, size * KIB, latency) for resource_id, size, latency in resources),
        )
        write_csv(folder / "requests.csv", ("client_id", "resource_id"), requests)


if __name__ == "__main__":
    main()
