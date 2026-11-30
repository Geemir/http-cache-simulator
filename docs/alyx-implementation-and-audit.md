# Simulator implementation and result validation

## Simulator implementation

The simulator replays requests in CSV row order against a single cache shared by all clients. A resource is identified by its explicit ID or by the URL built from its scheme, host, and path. The resource table gives its size in bytes and its origin latency in milliseconds. Each run starts with an empty cache. The simulator keeps a dictionary keyed by resource ID, a running count of bytes in the cache, and, for each resident resource, its insertion step, most recent access step, and access count since insertion.

A hit updates the access metadata and uses the configured hit latency. A miss uses the resource's origin latency and charges its full size to origin traffic. Under the three standard policies, a missed resource that fits is inserted after removing as many entries as needed. A resource larger than the entire cache bypasses it. FIFO removes the earliest insertion, LRU removes the least recently accessed entry, and LFU removes the entry accessed fewest times since insertion. LFU breaks ties by least recent access and starts a fresh count when a resource is reinserted.

The simulator accumulates results overall and for each client. Request hit rate is the fraction of requests served from the cache. Byte hit rate is the fraction of requested bytes served from the cache. Mean response time weights each request equally, and origin traffic sums the bytes served on misses. The optional per-request log records the outcome, evictions, cache contents, occupancy, latency, and cumulative hits and origin traffic.

## Validation against the course reference

We replayed the instructor's 15-request trace under FIFO, LRU, and LFU with a 100 KiB empty cache and a 5 ms hit latency. All 45 event rows agreed with the published results, including the hit or miss, evictions, cache contents in insertion order, occupancy, response time, and cumulative hits and origin traffic. Across the 15 requests, FIFO had 3 hits and 412 KiB of origin traffic, LRU had 3 hits and 394 KiB, and LFU had 4 hits and 362 KiB. Counts and byte totals matched exactly. The mean response times of 95.33, 92.33, and 84.33 ms agreed at the precision used in the answer key. [Reference validation details](baseline-validation.md)

## Independent short-trace check

The [resource table](../examples/alyx/resources.csv) and [request trace](../examples/alyx/requests.csv) use a 6 KiB empty cache, a 5 ms hit latency, and two alternating clients. A, B, C, and D occupy 1, 2, 3, and 1 KiB, and their origin latencies are 40, 60, 100, and 80 ms. By request 6, the cache contains A, B, and C and is full. A was inserted earliest, B was last used at step 3, and C has only one access. D therefore causes a different eviction under each policy.

| Step | Resource | FIFO | LRU | LFU |
| ---: | --- | --- | --- | --- |
| 1 | A | Miss | Miss | Miss |
| 2 | B | Miss | Miss | Miss |
| 3 | B | Hit | Hit | Hit |
| 4 | C | Miss | Miss | Miss |
| 5 | A | Hit | Hit | Hit |
| 6 | A | Hit | Hit | Hit |
| 7 | D | Miss, evict A | Miss, evict B | Miss, evict C |
| 8 | A | Miss, evict B | Hit | Hit |
| 9 | B | Miss, evict C | Miss, evict C | Hit |

| Policy | Request hits | Bytes served from cache | Origin traffic | Total response time | Mean response time |
| --- | ---: | ---: | ---: | ---: | ---: |
| FIFO | 3/9 | 4/14 KiB | 10 KiB | 395 ms | 43.89 ms |
| LRU | 4/9 | 5/14 KiB | 9 KiB | 360 ms | 40.00 ms |
| LFU | 5/9 | 7/14 KiB | 7 KiB | 305 ms | 33.89 ms |

All 27 hand-calculated events and all three summaries matched the simulator. From the repository root, run the command below once for each `--policy` value (`fifo`, `lru`, `lfu`) and use a separate event CSV for each run.

```shell
python -m cache_sim --resources examples/alyx/resources.csv --requests examples/alyx/requests.csv --capacity-bytes 6144 --hit-latency-ms 5 --policy fifo --events-csv alyx-fifo-events.csv
```

## Audit of the formal experiments

We audited the inputs and outputs from commit `ea29ad4` (the merge of PR #15). The [experiment plan](../experiments/oscar-proposed-plan.json) gives each policy the same resource table and ordered request trace for each workload, at capacities of 64, 100, 256, and 512 KiB. The batch runner launches a fresh simulation for each case with a 5 ms hit latency and the same origin latencies taken from the input. The five policies are FIFO, LRU, LFU, SIEVE, and Size-Gated SIEVE. Plain SIEVE provides a comparison that isolates the addition of the size gate.

- A complete batch replay reproduced the checked-in CSV byte for byte, covering 60 runs and all 200 rows (60 overall and 140 per-client).
- We separately ran all five policies at three workload/capacity pairs: repetitive at 64 KiB, sequential at 256 KiB, and mixed at 100 KiB. We checked all 3,600 request events against input order and the resource metadata, then recalculated the hit rates, mean latency, and byte totals from the events. All 50 corresponding overall and per-client rows matched the published CSV.
- We regenerated both PNGs from the replay data using Matplotlib 3.10.8. Both matched the committed figures byte for byte. The [hit-rate figure](../results/sieve-hit-rates.png) shows cache capacity in KiB and request hit rate as a percentage. The [latency figure](../results/sieve-client-latency.png) shows mean response time in milliseconds for the whole mixed trace and each client at 100 KiB. In that case, plain SIEVE and Size-Gated SIEVE had 85 and 118 hits out of 240 (35.4% and 49.2% on the plot), with mean response times of 148.35 and 133.15 ms (148.4 and 133.1 ms when the chart rounds the original values to one decimal place).

The audit found no discrepancies requiring correction. The full test suite passed all 17 tests under Python 3.12.14. [Formal results](../results/size-gated-sieve.csv) · [Plotting and reproduction instructions](size-gated-sieve.md#reproduce)

```shell
python -m unittest discover -s tests -v
python -m cache_sim.batch --plan experiments/oscar-proposed-plan.json --output alyx-audit-replay.csv
```
