# Synthetic workloads for the policy comparison

These are Oscar’s three workloads from [issue #6](https://github.com/Geemir/http-cache-simulator/issues/6). Ryan used the same six CSVs and four cache capacities in the final experiment merged in [PR #15](https://github.com/Geemir/http-cache-simulator/pull/15). Each run starts with an empty shared cache and a 5 ms hit latency. The input CSVs are under [`examples/oscar/workloads/`](../examples/oscar/workloads/).

| Workload folder | Requests | Resources | Client request counts | Access pattern |
| --- | ---: | ---: | --- | --- |
| `repetitive` | 240 | 4 | `repeat-a` 120, `repeat-b` 120 | Four shared hot files. The working set is 98 KiB. |
| `sequential` | 240 | 240 | `scan-a` 120, `scan-b` 120 | One pass over 240 different files. This workload should yield zero hits under all policies. |
| `mixed` | 240 | 105 | `repetitive` 120, `media` 40, `unpredictable` 80 | Repeated pages, one-time large media downloads and an interleaved browser with 20 shared-page requests. Most hot pages change halfway through. |

## What repeats and how large it is

| Workload | Resource | Size (KiB) | Requests |
| --- | --- | ---: | ---: |
| Repetitive | `hot_01` | 12 | 96 |
| Repetitive | `hot_02` | 18 | 72 |
| Repetitive | `hot_03` | 28 | 48 |
| Repetitive | `hot_04` | 40 | 24 |
| Mixed | `shared_home` | 12 | 50 |
| Mixed | `phase_a_primary` | 18 | 35 |
| Mixed | `phase_a_secondary` | 28 | 10 |
| Mixed | `phase_b_primary` | 32 | 35 |
| Mixed | `phase_b_secondary` | 40 | 10 |

Sequential files cycle through 8, 16, 24, 40, 64, 96, 144 and 224 KiB. Mixed media files cycle through 80, 140, 220 and 360 KiB. The 60 unique mixed browse files range from 8 to 64 KiB. Each resource table lists exact byte sizes and origin latencies in milliseconds.

## Generation method

- **Repetitive** uses 24 repetitions of a weighted ten-request motif. Two clients alternate and swap the starting position each repetition.
- **Sequential** requests the resource IDs in numeric order. Two clients alternate and swap the starting position every eight requests to balance the size categories they see.
- **Mixed** uses 40 six-request blocks. Each block orders requests as `repetitive`, `unpredictable`, `media`, `repetitive`, `unpredictable`, `repetitive`. The primary and secondary hot pages switch after block 20. The second unpredictable request in half of the blocks shares a hot page with the repetitive browser. The remaining unpredictable requests each consume one previously unused browse ID from a list shuffled with seed `20261119`.

From the simulator’s root, recreate the six CSVs in a separate folder with:

```shell
python examples/oscar/generate_workloads.py --output-dir regenerated-workloads
```

Running without `--output-dir` recreates the included input paths under `examples/oscar/workloads/`. The CSV row order is the request order. The synthetic format uses `resource_id,size_bytes,origin_latency_ms` for resources and `client_id,resource_id` for requests.

## Capacity sweep used in the final experiment

| Capacity (KiB) | Bytes | Reason |
| ---: | ---: | --- |
| 64 | 65,536 | The four repetitive files cannot all fit and all mixed media files exceed the cache. |
| 100 | 102,400 | Matches the course reference capacity. The repetitive working set fits and the 80 KiB mixed media files can compete for space. |
| 256 | 262,144 | Three of the four media sizes fit individually. |
| 512 | 524,288 | Every individual resource fits and different requests can still compete for space. |

## Verify the inputs and replay the experiment

Run the following from the repository root with Python 3.10 or newer. The commands replay the included CSVs with FIFO at 100 KiB and make a quick check that the input columns and resource IDs match.

```shell
python -m cache_sim --resources examples/oscar/workloads/repetitive/resources.csv --requests examples/oscar/workloads/repetitive/requests.csv --capacity-bytes 102400 --hit-latency-ms 5 --policy fifo
python -m cache_sim --resources examples/oscar/workloads/sequential/resources.csv --requests examples/oscar/workloads/sequential/requests.csv --capacity-bytes 102400 --hit-latency-ms 5 --policy fifo
python -m cache_sim --resources examples/oscar/workloads/mixed/resources.csv --requests examples/oscar/workloads/mixed/requests.csv --capacity-bytes 102400 --hit-latency-ms 5 --policy fifo
```

All three runs should report 240 requests. The respective hit counts are 236, 0 and 67.

Daniel’s batch runner replays three workloads at four capacities with five policies. It includes plain SIEVE as a separate comparison for Size-Gated SIEVE. The command below writes 60 overall rows and 140 per-client rows to a new CSV.

```shell
python -m cache_sim.batch --plan experiments/oscar-proposed-plan.json --output results/size-gated-sieve-replay.csv
```

The plan uses the four capacities shown above. See the [experiment write-up](size-gated-sieve.md) and [committed results](../results/size-gated-sieve.csv) for the results used in the report.
