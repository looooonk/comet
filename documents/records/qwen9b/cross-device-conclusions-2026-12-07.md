# Cross-device conclusions — 2026-12-07

Status of the COMET Qwen3.5-9B test50 lines as of 2026-12-07 18:02 ET. Only
measured, verified results are stated here; in-progress work is marked as such.

## Model

Every current run on every device uses the same model: Qwen/Qwen3.5-9B,
snapshot revision c202236235762e1c871ad0ccb60c8ee5ba337b9a. The A6000 line
(Insomnia recovery mirror), the Blackwell line (Yenna's test50) and the L4
line (pilot + fleet) are the same 9B model and the same qwen9b config family.
Yenna's Blackwell test50 runs are this same 9B, which is what makes the
cross-device comparison valid.

## Cross-device match (L4 vs A6000, with Blackwell where noted)

At shared or comparable points the results agree within seed noise:

- StreamingLLM with recovery=never at retention 50 scores 0/50 on L4 (all
  three seeds) and 0/50 on A6000.
- StreamingLLM-never floors on every device. L4: retention 90 gives 3/3/1
  across seeds 17/29/31, retentions 75 and 50 give 0/50. A6000: retentions 80
  and 50 give 0/50. Blackwell: retention 80 gives 0/50.
- R-KV is the only healthy method on all devices. L4 pilot, R-KV 90 + fixed
  recovery: 14/13/9 across seeds 17/29/31. A6000, R-KV 80 never: 12/50
  (seed 17), 15/50 (seed 29). Blackwell, R-KV 80: 15/50.
- The method ordering is identical across devices.
- The dominant failure mode on all devices is the shared 120-second
  wall-clock budget (attempts ending in timeout), not wrong answers and not
  memory: the L4 pilot had 0 OOM, with peak VRAM 20.05 GiB under the 21 GiB
  L4 cap.

## Caveats

- The retention grids only partially overlap: L4 runs a coarse grid
  {90, 75, 50, 25}; the A6000 mirror runs a fine grid {80, 50, 25, ...}.
  Most cross-device points are therefore comparable rather than identical.
- The head-to-head recovery comparison (R-KV 90 + fixed) has no finished
  A6000 test50 counterpart yet: the A6000 mirror fixed set is still in
  progress (580/3600 cells at 2026-12-07 18:02 ET, currently stalled on
  cluster node availability).
- The two device sets are never pooled; they are cross-checked qualitatively
  only.
- Scores are device-dependent; memory metrics are not.

## What the pilot was

The "pilot" was the Dec 6, 2026 qualification run on the L4 VM: one condition
(R-KV, retention 90, fixed recovery) x seeds 17/29/31 on test50, run before
the fleet launch to prove the L4 setup end-to-end. The qualification gates
passed: pytest 23/23, logit_cosine 0.99902, top10_overlap 0.8 against the
repo assert of >= 0.7. Its scores (14/13/9) are the gate result, not a
separate experiment.
