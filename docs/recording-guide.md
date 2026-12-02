# HOWTO for the four-person cache demo

## Run Oscar’s ten-request trace

Clone the repository or extract the ZIP. Open a terminal in the folder containing `README.md`, `cache_sim/` and `examples/`. The simulator needs Python 3.10 or newer and uses only the standard library. Run `python --version`. If needed, use `python3` on macOS or Linux, or `py -3` on Windows, in every command below.

The two inputs are `examples/oscar/demo/resources.csv` (file sizes in bytes and origin latencies in milliseconds) and `examples/oscar/demo/requests.csv` (client and file in request order). Run each policy with a fresh 102,400-byte cache and the default 5 ms hit latency.

```shell
python -m cache_sim --resources examples/oscar/demo/resources.csv --requests examples/oscar/demo/requests.csv --capacity-bytes 102400 --policy fifo --events-csv results/demo-fifo.csv
python -m cache_sim --resources examples/oscar/demo/resources.csv --requests examples/oscar/demo/requests.csv --capacity-bytes 102400 --policy lru --events-csv results/demo-lru.csv
python -m cache_sim --resources examples/oscar/demo/resources.csv --requests examples/oscar/demo/requests.csv --capacity-bytes 102400 --policy lfu --events-csv results/demo-lfu.csv
```

Each command prints JSON and writes ten event rows to its own CSV under `results/`. Compare the `overall` object with the table.

| Policy | Hits / requests | Origin bytes | Mean response (ms) | File evicted at step 7 |
| --- | ---: | ---: | ---: | --- |
| FIFO | 5/10 | 245,760 | 77.5 | A |
| LRU | 4/10 | 281,600 | 92 | B |
| LFU | 4/10 | 271,360 | 83 | C |

Open `results/demo-fifo.csv`. At step 3 Alice hits B after Ben fetched it. At step 8 all three policies miss on E, which is larger than the cache. Compare `cache_contents_oldest_first` at steps 7 and 8 to see which files stay resident. [Full hand calculation](oscar_hand_calculation.md)

## Troubleshooting

- **Python cannot find `cache_sim`, or an input file is missing.** Open the directory that contains both `cache_sim/` and `examples/`. A ZIP extraction can create an extra outer folder. Copy the commands there and keep the paths relative to that directory.
- **The event CSV cannot be written.** The output’s parent directory must exist and be writable. The commands above use the repository’s existing `results/` folder.
- **The simulator reports missing CSV headers.** For this demo, the first resource row must read `resource_id,size_bytes,origin_latency_ms` and the first request row `client_id,resource_id`. Check the spelling and comma delimiters. For the instructor CSVs, keep the `scheme,host,path` columns that identify each URL.
- **A request refers to an unknown resource.** Use the resource and request files from the same example. Match the resource ID on the reported request to its entry in the resource table.

## Recording schedule

Record the terminal and figures at a readable zoom. Each person has three minutes to explain their contribution.

| Time | Speaker | What to show and explain |
| --- | --- | --- |
| 0:00–3:00 | Oscar | Introduce the shared cache and the question of who benefits from a limited byte budget. Open the small resource and request CSVs under `examples/oscar/demo/`. Walk through a hit shared by two clients and explain how the 120 KiB file bypasses a 100 KiB cache. Introduce the repetitive, sequential, and mixed workloads you prepared. |
| 3:00–6:00 | Alyx | Use Oscar’s hand calculation and the exported events. At request 7 show FIFO removing A, LRU removing B, and LFU removing C. Explain LFU’s tie-break and reset on reinsertion. Show how you checked the three baselines against 45 instructor reference events. |
| 6:00–9:00 | Daniel | Run the three demo commands above. Show the overall JSON and one client’s metrics, then open the event CSV to connect an individual miss to its origin bytes. Show how your batch runner starts each case empty and exports the same columns for each policy. |
| 9:00–12:00 | Ryan | Show how a file larger than one quarter of capacity needs a second miss before admission. Explain the visited bit and eviction hand. Show the mixed-workload chart at 100 KiB from Oscar’s controlled experiment. Plain SIEVE gives 85 hits and Size-Gated SIEVE gives 118. Explain why the repetitive workload at the same capacity instead incurs two extra misses. End with which clients benefited and why. |

Once the four recordings are assembled, Oscar and Daniel should check duration and audio, open the unlisted YouTube link while signed out, and verify that the ZIP and that link are ready for Brightspace.
