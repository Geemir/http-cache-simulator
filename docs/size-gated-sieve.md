# Size-Gated SIEVE

On Oscar’s mixed trace at 100 KiB, Size-Gated SIEVE served 118 of 240 requests from cache, compared with 85 for plain SIEVE and 82 for LFU. The gain came from repeat visitors. All 40 media requests missed under every policy.

## Design and hypothesis

The primary measure is mean response time across requests. We also compare request and byte hit rates, origin bytes, and results for each client. Our hypothesis was that asking large files to demonstrate reuse before admission would protect small, frequently requested pages on a mixed trace. The 25% threshold and 64-key history are design choices held fixed throughout the sweep.

1. On a resident hit, set the visited bit and leave the object in insertion order.
2. On a miss, charge the full origin latency and object size. Bypass objects larger than capacity. Admit objects at or below one quarter of capacity immediately.
3. For a larger object that fits, remember its key on the first miss. Store up to 64 distinct waiting keys in FIFO order. A repeat while the key is present consumes that history entry and admits the object. The admission request still misses. After eviction a large object must qualify again.
4. When an admitted object needs space, scan from the hand toward newer entries, wrapping to the oldest. Clear each visited bit encountered and skip that entry. Remove the first unvisited entry and resume from its successor on the next eviction. Repeat until the object fits. Insert it as newest with its visited bit clear.

The visited bit and circular scan come from SIEVE. The SoCC paper motivates testing competition between traffic streams with different reuse patterns. Here, size and observed reuse drive admission. The simulator does not classify a client as human or AI. The history uses process memory for keys and does not count against the simulated object-byte capacity. [SIEVE, NSDI 2024](https://www.usenix.org/conference/nsdi24/presentation/zhang-yazhuo) · [Rethinking Web Cache Design for the AI Era, SoCC 2025](https://doi.org/10.1145/3772052.3772255)

For example, a 100 KiB cache holding twenty 4 KiB pages can defer a first request for a 45 KiB file without removing anything. Five new 4 KiB pages then fit. The sixth triggers the first eviction. If the original twenty pages have been revisited and the hand starts at the oldest, SIEVE clears their bits and removes the first one-off scan page.

## Experiment

We used the six CSVs and capacity plan supplied by Oscar on issue #6. Each trace contains 240 requests. The repetitive trace cycles through four files totaling 98 KiB. The sequential trace visits 240 distinct files. The mixed trace interleaves 120 repetitive, 40 media, and 80 unpredictable requests and changes the hot pages halfway through. The unpredictable client sometimes requests a shared hot page. [Oscar’s inputs](https://github.com/Geemir/http-cache-simulator/issues/6)

Daniel’s runner starts each case empty with 5 ms per hit, uses the resource table for miss latency, and preserves request order. At 64 KiB the repetitive working set exceeds capacity and every mixed media object is oversized. At 100 KiB the repetitive set fits and 80 KiB media files are eligible. At 256 KiB three of the four media sizes fit individually, and at 512 KiB all four fit. Plain SIEVE uses the same hand with immediate admission for every object that fits. This isolates the effect of the size gate.

## Findings

![Request hit percentages for five policies at four capacities in each workload](../results/sieve-hit-rates.png)

- **Mixed.** Size-Gated SIEVE had the lowest mean response time and origin traffic at all four capacities. At 100 KiB it used 10,522 KiB of origin traffic versus 11,126 KiB for plain SIEVE. Its mean response time fell from plain SIEVE’s 148.35 ms to 133.15 ms. At 64 KiB even the smallest media file exceeds capacity, so the gain there cannot come from deferring media. The gate also applies to eligible one-off browse files.
- **Repetitive.** LFU won at 64 KiB with 165 hits, compared with 153 for Size-Gated SIEVE. At 100 KiB the whole working set fits. The 28 and 40 KiB files each needed an extra miss to qualify, increasing origin traffic from 98 to 166 KiB and reducing hits from 236 to 234 relative to plain SIEVE. At 256 and 512 KiB every file passes the size test on first access and all five policies tie.
- **Sequential.** Every object is requested once. All rules deliver zero hits, 18,480 KiB of origin traffic and a 192.50 ms mean at every capacity.

![Mean response times for all clients combined and each mixed client at 100 KiB](../results/sieve-client-latency.png)

At 100 KiB, gating raised the repetitive client’s hit count from 75 to 98 out of 120 and the unpredictable client’s from 10 to 20 out of 80 relative to plain SIEVE. Their mean times fell from 54.62 to 29.62 ms and from 91.88 to 83.75 ms, respectively. The media client still averaged 542.50 ms. Since all its files were requested once, this trace cannot measure the cost to a media client that revisits large files. For a file requested exactly twice with room to keep it, immediate admission gives a second-request hit while the gate downloads it twice. The measured gains apply to these deterministic traces and simulated latencies.

## Reproduce

From the repository root, run:

```shell
python -m unittest discover -s tests -v
python -m cache_sim.batch --plan experiments/oscar-proposed-plan.json --output results/size-gated-sieve.csv
```

The CSV contains 60 overall rows and 140 client rows. To regenerate the two figures, run `uv run --no-project --with matplotlib==3.10.8 python experiments/plot_sieve.py`, or run the script with that plotting package installed. [Raw results](../results/size-gated-sieve.csv)

**中文摘要**：大于缓存容量四分之一、但单个仍放得下的文件，第一次请求只记下名称，近期第二次请求才存入缓存。100 KiB 混合负载下，与普通 SIEVE 相比，平均响应时间从 148.35 ms 降至 133.15 ms。重复访问工作集能完整放入 100 KiB 时，两次额外下载反而使源站流量增加 68 KiB。顺序访问没有重复请求，五种规则表现相同。
