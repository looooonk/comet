# L4 fleet group 1: Appendix E recovery of per-cell decode and memory counters (2026-12-18)

Record prepared 2026-12-18 for the COMET paper (SLLM Final Project Report), Appendix E, "Recovery cost and failure modes on the L4". The Appendix E opening table carries decode throughput, peak KV memory, and GPU memory for the fully measured method and retention combinations, and dashes where the fleet exports did not carry the counters. This record recovers the three metrics for fleet group 1 from the original run records, states the provenance and the aggregation rule, lists the values filled into Appendix E, and documents why the group 3 rows keep their dashes.

No experiment was re-run for this record. Elapsed time was never converted into a decode rate, and no batch maximum is presented as a mean of per-cell peaks.

## Provenance

Source for every group 1 number below: the per-unit scores.json files of the local fleet group 1 mirror, runs/fleet-g1/test50-recovery-mirror-v1-{n1,m1,d1}-seed{17,29,31}/scores.json (units n1 = never, m1 = fixed@4, d1 = dynamic; the same data is in each unit's cells/<cell>/cell.json). Each attempt in those files carries a metrics object with recorded counters: decode_tokens, decode_seconds, generated_tokens, peak_kv_bytes, peak_kv_cache_bytes, peak_total_vram_bytes, estimated_peak_total_vram_upper_bytes, peak_torch_allocated_bytes.

Coverage cross-check: the repo record documents/records/qwen9b/l4-fleet-g1-final-results-2026-12-09.json (branch chad) lists exactly these 9 units and 1350 of 1350 cells. That record itself carries none of the counter fields, which is why group 1 looked blank in the appendix; the mirrored unit files are richer than the repo export.

## Definitions

Per cell, over all of the cell's attempts (1 or 2 per cell):

- Decode throughput for a cell: sum of metrics.decode_tokens over attempts divided by sum of metrics.decode_seconds over attempts. Both counters are recorded decode-phase values in the same record; total elapsed time is never used.
- Peak KV for a cell: max over attempts of metrics.peak_kv_bytes (equal to metrics.peak_kv_cache_bytes in the sampled records).
- GPU memory for a cell: max over attempts of metrics.peak_total_vram_bytes (device-wide samples every 10 ms and at forward boundaries, per metrics.total_peak_kind). The variant column uses metrics.estimated_peak_total_vram_upper_bytes the same way.

Aggregates per condition and seed are over the 50 cells of that condition and seed: mean and median of the per-cell values, plus the pooled decode rate (total decode tokens over total decode seconds). The Appendix E table aggregates further: for decode rate and peak memory it averages the three seed estimates equally, which is the rule stated in the appendix text.

Coverage caveat, stated once for the whole record: in many attempts the metrics.metric_coverage object flags decode_seconds as partial and decode_tokens as lower_bound (in unit n1-seed17, 139 of 198 attempts; 58 attempts flag both complete, 1 attempt has an empty coverage object). As a robustness check, the pooled rate restricted to attempts whose coverage flags both decode fields complete is also listed in the decode table; it differs from the all-attempts pooled rate by at most 0.03 tokens per second in every condition and seed, so the aggregates are insensitive to the partial counters.

One cell (streamingllm_90_never, seed 17) recorded zero total decode seconds and is excluded from that row's rate statistics (n = 49 there); its memory values are included.

## Decode throughput, tokens per second

| Condition | Seed | Cells n | Attempts n | Complete-coverage attempts n | Mean of per-cell rates | Median of per-cell rates | Pooled rate | Pooled rate, complete-coverage attempts only |
|---|---|---|---|---|---|---|---|---|
| streamingllm_90_never | 17 | 50 (rates 49) | 62 | 12 | 13.44 | 13.46 | 13.44 | 13.46 |
| streamingllm_90_never | 29 | 50 (rates 50) | 66 | 16 | 13.48 | 13.50 | 13.49 | 13.49 |
| streamingllm_90_never | 31 | 50 (rates 50) | 62 | 16 | 13.49 | 13.51 | 13.50 | 13.50 |
| streamingllm_75_never | 17 | 50 (rates 50) | 72 | 28 | 13.43 | 13.44 | 13.43 | 13.45 |
| streamingllm_75_never | 29 | 50 (rates 50) | 76 | 30 | 13.45 | 13.45 | 13.45 | 13.47 |
| streamingllm_75_never | 31 | 50 (rates 50) | 74 | 25 | 13.45 | 13.46 | 13.45 | 13.48 |
| streamingllm_50_never | 17 | 50 (rates 50) | 64 | 18 | 13.31 | 13.32 | 13.31 | 13.32 |
| streamingllm_50_never | 29 | 50 (rates 50) | 62 | 15 | 13.36 | 13.36 | 13.36 | 13.38 |
| streamingllm_50_never | 31 | 50 (rates 50) | 74 | 29 | 13.37 | 13.36 | 13.37 | 13.39 |
| streamingllm_90_fixed | 17 | 50 (rates 50) | 64 | 17 | 13.55 | 13.59 | 13.55 | 13.57 |
| streamingllm_90_fixed | 29 | 50 (rates 50) | 67 | 19 | 13.50 | 13.51 | 13.50 | 13.49 |
| streamingllm_90_fixed | 31 | 50 (rates 50) | 63 | 17 | 13.59 | 13.61 | 13.59 | 13.58 |
| streamingllm_75_fixed | 17 | 50 (rates 50) | 73 | 29 | 13.56 | 13.57 | 13.56 | 13.58 |
| streamingllm_75_fixed | 29 | 50 (rates 50) | 76 | 30 | 13.47 | 13.47 | 13.47 | 13.48 |
| streamingllm_75_fixed | 31 | 50 (rates 50) | 74 | 28 | 13.58 | 13.58 | 13.58 | 13.58 |
| streamingllm_50_fixed | 17 | 50 (rates 50) | 64 | 18 | 13.37 | 13.37 | 13.37 | 13.40 |
| streamingllm_50_fixed | 29 | 50 (rates 50) | 62 | 15 | 13.40 | 13.40 | 13.40 | 13.38 |
| streamingllm_50_fixed | 31 | 50 (rates 50) | 75 | 31 | 13.49 | 13.49 | 13.49 | 13.50 |
| streamingllm_90_dynamic | 17 | 50 (rates 50) | 63 | 15 | 13.52 | 13.55 | 13.53 | 13.55 |
| streamingllm_90_dynamic | 29 | 50 (rates 50) | 63 | 16 | 13.58 | 13.60 | 13.58 | 13.59 |
| streamingllm_90_dynamic | 31 | 50 (rates 50) | 60 | 15 | 13.47 | 13.46 | 13.47 | 13.50 |
| streamingllm_75_dynamic | 17 | 50 (rates 50) | 73 | 31 | 13.56 | 13.57 | 13.56 | 13.57 |
| streamingllm_75_dynamic | 29 | 50 (rates 50) | 77 | 33 | 13.58 | 13.59 | 13.58 | 13.59 |
| streamingllm_75_dynamic | 31 | 50 (rates 50) | 74 | 25 | 13.40 | 13.41 | 13.40 | 13.42 |
| streamingllm_50_dynamic | 17 | 50 (rates 50) | 64 | 19 | 13.46 | 13.48 | 13.46 | 13.49 |
| streamingllm_50_dynamic | 29 | 50 (rates 50) | 62 | 17 | 13.51 | 13.51 | 13.51 | 13.51 |
| streamingllm_50_dynamic | 31 | 50 (rates 50) | 74 | 32 | 13.30 | 13.30 | 13.30 | 13.31 |

## Peak KV memory, MiB (per-cell max over attempts, aggregated over the 50 cells)

| Condition | Seed | Cells n | Mean | Median | Max |
|---|---|---|---|---|---|
| streamingllm_90_never | 17 | 50 | 197.4 | 173.8 | 402.6 |
| streamingllm_90_never | 29 | 50 | 179.6 | 152.9 | 351.3 |
| streamingllm_90_never | 31 | 50 | 172.8 | 146.2 | 448.7 |
| streamingllm_75_never | 17 | 50 | 118.4 | 117.1 | 232.9 |
| streamingllm_75_never | 29 | 50 | 121.9 | 117.2 | 287.5 |
| streamingllm_75_never | 31 | 50 | 120.9 | 117.0 | 206.4 |
| streamingllm_50_never | 17 | 50 | 100.1 | 90.1 | 204.0 |
| streamingllm_50_never | 29 | 50 | 86.5 | 80.3 | 172.6 |
| streamingllm_50_never | 31 | 50 | 91.8 | 83.1 | 174.1 |
| streamingllm_90_fixed | 17 | 50 | 204.1 | 183.0 | 454.8 |
| streamingllm_90_fixed | 29 | 50 | 178.3 | 153.1 | 352.0 |
| streamingllm_90_fixed | 31 | 50 | 172.6 | 146.5 | 452.3 |
| streamingllm_75_fixed | 17 | 50 | 120.2 | 118.0 | 228.9 |
| streamingllm_75_fixed | 29 | 50 | 124.9 | 118.1 | 304.2 |
| streamingllm_75_fixed | 31 | 50 | 123.7 | 117.6 | 211.9 |
| streamingllm_50_fixed | 17 | 50 | 125.8 | 128.5 | 208.8 |
| streamingllm_50_fixed | 29 | 50 | 110.8 | 125.6 | 165.5 |
| streamingllm_50_fixed | 31 | 50 | 116.7 | 130.3 | 185.3 |
| streamingllm_90_dynamic | 17 | 50 | 204.6 | 187.6 | 404.5 |
| streamingllm_90_dynamic | 29 | 50 | 179.2 | 153.4 | 358.8 |
| streamingllm_90_dynamic | 31 | 50 | 172.8 | 146.1 | 453.2 |
| streamingllm_75_dynamic | 17 | 50 | 119.2 | 117.7 | 224.9 |
| streamingllm_75_dynamic | 29 | 50 | 124.1 | 117.5 | 304.2 |
| streamingllm_75_dynamic | 31 | 50 | 122.5 | 116.9 | 219.0 |
| streamingllm_50_dynamic | 17 | 50 | 128.3 | 90.9 | 199.0 |
| streamingllm_50_dynamic | 29 | 50 | 91.0 | 81.1 | 194.5 |
| streamingllm_50_dynamic | 31 | 50 | 109.4 | 82.5 | 206.1 |

## GPU memory, GiB (per-cell max over attempts of peak_total_vram_bytes, aggregated over the 50 cells)

| Condition | Seed | Cells n | Mean | Median | Max | Mean of estimated_peak_total_vram_upper_bytes variant | Mean of peak_torch_allocated_bytes variant |
|---|---|---|---|---|---|---|---|
| streamingllm_90_never | 17 | 50 | 19.544 | 19.985 | 20.047 | 19.559 | 17.809 |
| streamingllm_90_never | 29 | 50 | 19.919 | 19.979 | 20.045 | 19.937 | 18.107 |
| streamingllm_90_never | 31 | 50 | 19.867 | 19.933 | 20.045 | 19.884 | 18.081 |
| streamingllm_75_never | 17 | 50 | 19.405 | 19.351 | 20.010 | 19.411 | 17.931 |
| streamingllm_75_never | 29 | 50 | 19.466 | 19.368 | 20.035 | 19.473 | 17.941 |
| streamingllm_75_never | 31 | 50 | 19.459 | 19.362 | 20.021 | 19.466 | 17.939 |
| streamingllm_50_never | 17 | 50 | 19.252 | 19.251 | 20.045 | 19.262 | 17.880 |
| streamingllm_50_never | 29 | 50 | 18.896 | 18.864 | 20.035 | 18.897 | 17.836 |
| streamingllm_50_never | 31 | 50 | 19.092 | 18.841 | 20.039 | 19.111 | 17.860 |
| streamingllm_90_fixed | 17 | 50 | 19.945 | 19.988 | 20.047 | 19.968 | 18.181 |
| streamingllm_90_fixed | 29 | 50 | 19.920 | 19.979 | 20.047 | 19.940 | 18.103 |
| streamingllm_90_fixed | 31 | 50 | 19.874 | 19.938 | 20.045 | 19.896 | 18.081 |
| streamingllm_75_fixed | 17 | 50 | 19.417 | 19.351 | 19.973 | 19.432 | 17.938 |
| streamingllm_75_fixed | 29 | 50 | 19.502 | 19.377 | 20.047 | 19.515 | 17.953 |
| streamingllm_75_fixed | 31 | 50 | 19.471 | 19.359 | 19.994 | 19.484 | 17.948 |
| streamingllm_50_fixed | 17 | 50 | 19.577 | 19.885 | 19.994 | 19.643 | 17.963 |
| streamingllm_50_fixed | 29 | 50 | 19.280 | 19.885 | 19.994 | 19.331 | 17.915 |
| streamingllm_50_fixed | 31 | 50 | 19.444 | 19.885 | 20.045 | 19.490 | 17.938 |
| streamingllm_90_dynamic | 17 | 50 | 19.946 | 20.000 | 20.047 | 19.968 | 18.183 |
| streamingllm_90_dynamic | 29 | 50 | 19.915 | 19.973 | 20.043 | 19.941 | 18.105 |
| streamingllm_90_dynamic | 31 | 50 | 19.870 | 19.938 | 20.047 | 19.886 | 18.082 |
| streamingllm_75_dynamic | 17 | 50 | 19.408 | 19.351 | 20.010 | 19.415 | 17.933 |
| streamingllm_75_dynamic | 29 | 50 | 19.469 | 19.377 | 20.047 | 19.478 | 17.948 |
| streamingllm_75_dynamic | 31 | 50 | 19.457 | 19.362 | 20.047 | 19.465 | 17.945 |
| streamingllm_50_dynamic | 17 | 50 | 19.328 | 19.295 | 19.994 | 19.357 | 17.967 |
| streamingllm_50_dynamic | 29 | 50 | 18.906 | 18.899 | 19.973 | 18.912 | 17.849 |
| streamingllm_50_dynamic | 31 | 50 | 19.102 | 18.841 | 19.994 | 19.120 | 17.912 |

## Values filled into Appendix E (three-seed equal averages, as printed in the paper)

Filled 2026-12-18 into appendix/resources.tex and verified in the compiled PDF (0 errors, 17 pages). Format follows the table: tokens per second and GiB to two decimals, KV to whole MiB. Recomputing these from the per-seed means as rounded in the tables above can differ by one unit in the last place on the 75 percent rows, because the per-seed means above are themselves rounded.

| Condition | Decode throughput (tokens/s) | Peak KV (MiB) | GPU memory (GiB) |
|---|---|---|---|
| streamingllm_90_never | 13.47 | 183 | 19.78 |
| streamingllm_90_fixed | 13.55 | 185 | 19.91 |
| streamingllm_90_dynamic | 13.52 | 186 | 19.91 |
| streamingllm_75_never | 13.44 | 121 | 19.45 |
| streamingllm_75_fixed | 13.54 | 123 | 19.46 |
| streamingllm_75_dynamic | 13.51 | 122 | 19.45 |
| streamingllm_50_never | 13.35 | 93 | 19.08 |
| streamingllm_50_fixed | 13.42 | 118 | 19.43 |
| streamingllm_50_dynamic | 13.42 | 110 | 19.11 |

## Filled later on 2026-12-18: PFLOP and the Recovery columns

An earlier version of this record stated that the PFLOP column and the Recovery columns for the StreamingLLM rows remained open. Both were filled later the same evening, after the three metrics above, and verified in the compiled paper (Appendix E, page 15; the compile finished with 0 errors and the paper stays at 17 pages).

### PFLOP for the nine StreamingLLM rows

| Condition | PFLOP |
|---|---|
| streamingllm_90_never | 20.53 |
| streamingllm_90_fixed | 26.31 |
| streamingllm_90_dynamic | 25.70 |
| streamingllm_75_never | 19.20 |
| streamingllm_75_fixed | 21.62 |
| streamingllm_75_dynamic | 20.19 |
| streamingllm_50_never | 19.73 |
| streamingllm_50_fixed | 27.14 |
| streamingllm_50_dynamic | 24.02 |

Each value is the sum of the recorded per-attempt estimated_flops over all attempts in the same fleet-g1 mirror unit files used above, divided by 1e15. Six attempts across the nine units carry no estimated_flops and contribute nothing to the sums.

### Recovery Admitted and s/cell for the six fixed@4 and dynamic rows

| Condition | Admitted | Recovery (s/cell) |
|---|---|---|
| streamingllm_90_fixed | 56 | 2.12 |
| streamingllm_90_dynamic | 49 | 2.19 |
| streamingllm_75_fixed | 33 | 0.92 |
| streamingllm_75_dynamic | 10 | 0.41 |
| streamingllm_50_fixed | 99 | 2.63 |
| streamingllm_50_dynamic | 44 | 1.63 |

These were computed under the repo's own recovery_summary definition (src/comet/analysis/observations.py on main): Admitted is the count of triggered recovery events whose result.admitted is true over the row's 150 cells, and s/cell is the sum of result.seconds over triggered events divided by 150. That arithmetic reproduces Yenna's printed Appendix E values exactly on every checkable row (StreamingLLM 25 dynamic: 107 and 4.26; R-KV 90 fixed: 219 and 9.25; R-KV 90 dynamic: 190 and 8.71; R-KV 75 fixed: 200 and 8.46; R-KV 75 dynamic: 189 and 8.89). Group 1 coverage is complete: every triggered event carries an admitted flag and a seconds value, and there are no denials, so no star applies. The admitted counts also match the per-attempt rebuilds sums computed independently from the same unit files.

### Group 3 PFLOP recheck

No estimated_flops exists for group 3 in any reachable file: the attempts export on main (l4-fleet-g3-attempts-2026-12-10.csv) carries rebuilds and a timings breakdown but no flops column, and the group 3 status record contains the string flop zero times. The group 3 rows therefore keep their dashes in all four metrics (decode throughput, peak KV, GPU memory, and PFLOP).

### Correction note on Attempts Total

The Attempts Total values printed in Appendix E match the mirror records exactly. An apparent mismatch that surfaced during the 2026-12-18 work came from a transcription error in an expedited first read of the table, not from the paper and not from the records.

## Group 3 (R-KV 50 and 25, AgentKV 90): not recoverable, rows keep their dashes

Source checked: documents/records/qwen9b/l4-fleet-g3-status-2026-12-08.json on branch main (landed via the henry/consolidated merge), plus every other branch tree and local mirror reachable on 2026-12-18. No per-cell export with decode or memory counters for group 3 exists in any of them. The status record is a unit-level summary: per unit it carries oracle_successes, first_attempt_successes, attempts, and attempt_statuses per condition, and nothing finer. The per-cell export for group 3 that does exist (l4-fleet-g3-cells-2026-12-10.csv, on main) carries outcomes and elapsed and budget times only, no decode counters and no memory readings.

- Decode throughput: not recoverable. The string decode_seconds appears 0 times in the status record and decode_tokens appears only inside the rented-host pilot block. The only decode_tokens_per_second values in the record are 6 numbers from 3 attempts of a single train-split pilot cell (34d9492_1-rkv_90_fixed-17) run twice for a host comparison (11.69 and 11.44 tokens per second, rented host versus Google machine). Those are pilot host-qualification numbers, not test50 fleet cells, and they cover none of the 9 group 3 condition-seeds.
- Peak KV memory: not recoverable. No peak_kv field of any kind exists in the record (0 occurrences), and no per-cell memory reading was exported anywhere reachable.
- GPU memory: not recoverable at per-cell or per-condition granularity. The record carries exactly one peak_total_vram_bytes per unit, 21527265280 bytes (20.05 GiB), identical for all 9 units (n3, m3, d3 at seeds 17, 29, 31), plus 21529362432 bytes (20.06 GiB) in each host qualification block. A single unit-level maximum like this is a batch maximum; it does not vary by condition or seed and must not be presented as a mean of per-cell peaks.

Appendix E therefore keeps dashes for the R-KV 50, R-KV 25, and AgentKV 90 rows. The appendix text already states that dashes indicate unavailable data, so the table stays internally consistent.

Group 3 extra timing data that does survive, for completeness: rebuild_seconds_at_context_limit per method in the rented-host qualification block (streamingllm 21.16 s, rkv 22.36 s, agentkv 21.42 s) and rebuild_seconds per attempt in the pilot block. Neither is a per-cell fleet statistic.
