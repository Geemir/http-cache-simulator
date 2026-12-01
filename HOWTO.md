# Run the shared HTTP cache simulator

Open a terminal in the extracted folder containing `cache_sim/`, `experiments/` and this file. Use Python 3.10 or later. The simulator, batch runner, characterization and checks use the Python standard library and require no build or install step. If `python` points to an older interpreter, use `python3` on macOS or Linux, or `py -3` on Windows.

## 1. Check the installation and reference trace

```sh
python --version
python -m unittest discover -s tests -v
python -m cache_sim --resources resources.csv --requests requests_reference.csv --capacity-bytes 102400 --hit-latency-ms 5 --policy fifo --events-csv results/reference-fifo-replay.csv --cache-diagnostics
```

Expect 18 passing tests. FIFO reports 15 requests, 3 hits, 421,888 origin bytes, and a 95.33 ms mean. The event CSV records every request and its resulting cache state. Change `--policy` to `lru` or `lfu` to compare the other baselines. The instructor answer files are `expected_fifo.csv`, `expected_lru.csv`, `expected_lfu.csv`, and `reference_trace_answer_key.md`.

## 2. Reproduce the results and verify the export

```sh
python -m cache_sim.batch --plan experiments/course-plan.json --cache-diagnostics --output results/rebuilt-course-matrix.csv
python -m experiments.characterize
python -m experiments.verify_course --matrix results/rebuilt-course-matrix.csv
python -c "from pathlib import Path; assert Path('results/rebuilt-course-matrix.csv').read_bytes() == Path('results/course-matrix.csv').read_bytes(); print('Matrix matches')"
```

The course plan uses `resources.csv` and `requests_repetitive.csv`, `requests_sequential.csv`, and `requests_mixed.csv`. It starts a fresh shared cache for each of 90 combinations (three workloads, six capacities, five policies). The resulting CSV has one overall row and six per-client rows per run. Expect 630 rows and 270,000 checked events. Select `capacity_bytes=5242880` for the 5 MiB comparison, and additionally `workload=mixed` for the client comparison.

The CSV records byte counts in bytes, average response times in milliseconds, and hit-rate and utilization ratios on a 0–1 scale. `evictions` counts removed objects, so one insertion can contribute more than one. `oversized_requests` counts requests for files strictly larger than capacity. `average_utilization_ratio` averages the occupied fraction after each request. These three diagnostics describe the shared cache, so they appear on the overall rows. An empty trace or zero-capacity cache has zero average utilization.

## 3. Rebuild the report figures

Prebuilt vector figures are in `results/course-popularity.pdf`, `results/course-capacity.pdf` and `results/course-clients.pdf`. To rebuild them, install ReportLab in a Python environment and run the plot module from this folder.

```sh
python -m pip install reportlab==4.4.9
python -m experiments.plot_course
```

To reproduce Oscar's smaller controlled workloads, run the following command. Its output matches `results/size-gated-sieve.csv` (60 runs, 200 rows). The plots and their optional Matplotlib command are in [Ryan's supplemental analysis](docs/size-gated-sieve.md#reproduce).

```sh
python -m cache_sim.batch --plan experiments/oscar-proposed-plan.json --output results/rebuilt-oscar-matrix.csv
```

## Command options and troubleshooting

- Run `python -m cache_sim --help` for the trace, capacity, policy, hit latency, event log, and diagnostics options. The default capacity is 102,400 bytes and the default latency is 5 ms per hit.
- If Python reports `No module named cache_sim` or a file is missing, open the terminal at the extracted project root. Paths in the batch plan are relative to the plan file. Paths passed on the CLI are relative to your terminal directory.
- Use matching resource keys in the two CSVs. Course-format keys use `scheme`, `host`, and `path`. Synthetic inputs can use `resource_id`. Resource rows also need `size_bytes` and `origin_latency_ms`, and request rows need `client_id`. The simulator processes request rows in file order.
- To show eviction choices in a short demo, use the commands and expected output in [Oscar's hand calculation](docs/oscar_hand_calculation.md).
