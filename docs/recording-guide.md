# Four-person simulator demonstration

Record the terminal and figures at a readable zoom. Each person has three minutes and should explain their own contribution. Run the commands from the extracted project root with Python 3.10 or later.

| Time | Speaker | What to show and explain |
| --- | --- | --- |
| 0:00–3:00 | Oscar | Introduce the shared cache and the question of who benefits from a limited byte budget. Open the small resource and request CSVs under `examples/oscar/demo/`. Walk through a hit shared by two clients and explain how the 120 KiB file bypasses a 100 KiB cache. Introduce the repetitive, sequential, and mixed workloads you prepared. |
| 3:00–6:00 | Alyx | Use Oscar’s hand calculation and the exported events. At request 7 show FIFO removing A, LRU removing B, and LFU removing C. Explain LFU’s tie-break and reset on reinsertion. Show how you checked the three baselines against 45 instructor reference events. |
| 6:00–9:00 | Daniel | Live-run the commands below. Show the overall JSON and one client’s metrics, then open the event CSV to connect an individual miss to its origin bytes. Show how your batch runner starts each case empty and exports the same columns for each policy. |
| 9:00–12:00 | Ryan | Show how a file larger than one quarter of capacity needs a second miss before admission. Explain the visited bit and eviction hand. Show the mixed-workload chart at 100 KiB from Oscar’s controlled experiment. Plain SIEVE gives 85 hits and Size-Gated SIEVE gives 118. Explain why the repetitive workload at the same capacity instead incurs two extra misses. End with which clients benefited and why. |

```shell
python -m cache_sim --resources examples/oscar/demo/resources.csv --requests examples/oscar/demo/requests.csv --capacity-bytes 102400 --policy fifo --events-csv results/demo-fifo.csv
python -m cache_sim --resources examples/oscar/demo/resources.csv --requests examples/oscar/demo/requests.csv --capacity-bytes 102400 --policy lru --events-csv results/demo-lru.csv
python -m cache_sim --resources examples/oscar/demo/resources.csv --requests examples/oscar/demo/requests.csv --capacity-bytes 102400 --policy lfu --events-csv results/demo-lfu.csv
```

FIFO should report five hits in ten requests, 245,760 origin bytes and 77.5 ms mean latency. Once the four recordings are assembled, Oscar and Daniel should check duration and audio, open the unlisted YouTube link while signed out, and verify that the ZIP and that link are ready for Brightspace.
