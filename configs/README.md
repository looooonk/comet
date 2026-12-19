# Configurations

The current study uses Qwen3.5-9B through the shared hybrid backend.

| Directory | Contents |
| --- | --- |
| `qwen9b/l4/` | Capability baseline, compression and budget pilots, fine grid, diagnostic, dev confirmation and frozen test; the [L4 grid](../experiments/README.md#l4-run-map) with prepared inputs for all four groups, frozen inputs for groups 2 and 3 and a frozen full-cache control |
| `qwen9b/blackwell/` | Train/dev pilots, the frozen test grid, corrective replication and dev recovery studies listed below |
| `qwen9b/a6000/` | RTX A6000 dev cohort: qualification smoke and interruption check, reference arms, rebuild before the first action, the thirty-eight-task confirmation, the retry curve and the two exploratory controls studies, each with four condition groups, plus the controls smoke, the three-group 80% retention study, the prompt-budget smoke and two three-group prompt-budget studies, the eviction-schedule smoke and its four-group and three-group studies, the two retry-mix studies on the confirmation tasks, the four retry arms on the confirmation tasks for one rented host, and the reference-schedule smoke with its two two-group studies. Also holds the pilots and prepared configurations of the team's test50 recovery mirror |
| `qwen9b/a100/` | A100 80GB cohort: qualification smoke and interruption check, the memory-cap search with its baseline seeds, full-cache reference and six first-round configurations, the dev confirmation of the kept policy at two entry budgets, and the declared eviction-schedule replication |
| `qwen9b/checks/` | Process-interruption validation inputs |
| `examples/` | Legacy schema/integration examples used by regression tests |
| `diagnostics/` | Pinned numerical-reference inputs for the legacy backend |

`qwen9b/base.json` contains common fields; select a study file, not the base.
`extends` paths are relative to the child file. Objects merge one level and lists
replace in full. Every retained study resolves to its original settings and
configuration hash, including `qwen9b/l4/final-v1.json` and its freeze evidence.
Superseded pilot versions and the unexecuted Blackwell test plan are in Git history.

## Blackwell studies

| Configuration | Scope and evidence |
| --- | --- |
| `test50-v1.json` | Frozen 50-task, 26-condition compression grid; eight partitions. [Design and results](../documents/records/qwen9b/test50-final.md) |
| `test50-cuda-repair-v2.json` | Separate five-condition corrective replication on the same 50 tasks; matching gates in `cuda-repair-dev-v1.json`. [Investigation](../documents/records/qwen9b/agentkv90-investigation.md) |
| `dev19-recovery-v1.json` | 19-family, 29-condition recovery matrix, seed 17; four groups. [Findings](../documents/records/qwen9b/dev19-recovery.md) |
| `dev19-recovery-v2.json` | Same recovery matrix with seeds 29 and 31; eight groups. [Design and launch history](../documents/records/qwen9b/dev19-recovery-design.md#seed-replicate) |
| `dev19-frontier-v1.json` | Supplemental R-KV and AgentKV retention grid; seven groups. [Design and launch history](../documents/records/qwen9b/dev19-recovery-design.md#supplemental-retention-frontier) |
| `dev19-trigger-v1/` | Four fixed-trigger thresholds at 50% retention. [Design and launch history](../documents/records/qwen9b/dev19-recovery-design.md#supplemental-trigger-timing) |

These configurations describe separate studies. A declared configuration is not
evidence of a completed run; consult its linked record for execution status,
invalid launches and comparison limits.

## New configurations

For a new study, copy an appropriate configuration to a new version. Declare tasks,
split, paired seeds, model/tokenizer pins, prompt, sampling, context/output limits,
time/memory caps, retention, recovery thresholds and attempt ceiling. Validate with
`comet validate CONFIG`. Freeze test settings after train/dev qualification; never
edit a parent of an active or frozen study. See the
[workflow](../documents/experiments.md) and [results](../documents/records/README.md).
