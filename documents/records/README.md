# Experiment records

[Results and figures](../results.md) · [Reproduction](../reproduce.md) · [Timing and corrections](../compute.md)

For a guided view of the studies, settings, figures and reproducibility conditions,
start with the [experiment ledger](../../experiments/README.md). This directory
retains the dated evidence and canonical artifacts that ledger entries cite.

The completed Qwen3.5-9B studies use AppWorld, paired tasks and offline scoring.
The Blackwell compression grid has 50 held-out task families per condition;
the separate recovery matrix has 19 dev families, one seed in the first study
and three with its replicate. Later dev studies ran on an RTX A6000 cohort and
an A100 80GB cohort, and a test-split recovery mirror ran on L4 machines.
Earlier L4 and Blackwell pilots have smaller samples. Keep hardware cohorts and train/dev/test
stages separate. Oracle success assumes perfect selection among attempts;
uncertainty and runtime failures limit claims of a general ranking.

The exploratory RTX A6000 studies flagged below were awaiting team review
when recorded. Completion refers to execution and scoring.

## Completed studies

- [Main L4 comparison](../results.md#recovery-on-held-out-tasks-l4-50-test-tasks-three-seeds)
  with [group exports and full-cache control](../../experiments/README.md#l4-run-map).
- [Fixed@2 and longer deadline](../followups.md) with sources for all three
  selectors. For the 1,800-second study use [corrected cell times](../compute.md#correction-to-the-1800-second-record)
  in place of the summed attempt times in the original summary.

- [L4 recovery grid and group 2 results](qwen9b/l4-g2-test50/README.md)
  covers all 36 team conditions and both success metrics. Group 2 includes
  nine scored runs, 1,350 cells and 1,830 attempts.
- [AgentKV recovery timing on RTX A6000](qwen9b/a6000-dev19-timing/README.md) compares six rebuild policies on 19 paired dev tasks at 50% retention.

- [AgentKV recovery on NVIDIA L4](qwen9b/l4-g4-test50/README.md) covers nine scored batches, 50 test tasks, three seeds and three KV retention levels.

- [Fifty-task final results](qwen9b/test50-final.md): all 26 conditions and 1,300
  evaluations, with full-range and 0-50% success plots, resource plots, CSV and
  paired uncertainty. Execution and scoring completed on November 10, 2026.
  This never-rebuild study retains the CUDA-contaminated AgentKV 90% result.
- [Fifty-family study design](qwen9b/test50-design.md): frozen task selection,
  matched settings, qualification and execution history.
- [Fifty-task corrective replication](qwen9b/test50-cuda-repair.md): five
  conditions, 250 scored cells and no CUDA errors or OOMs, completed November 11.
  AgentKV 90% reaches 20%, versus 18% at 80%; shared-storage delays limit
  accuracy comparisons. Separate from the original compression grid.
- [Nineteen-family dev recovery findings](qwen9b/dev19-recovery.md): the core
  29-condition matrix with both recovery policies, 551 cells and 963 attempts,
  completed November 10, 2026, and its seed replicate on seeds 29 and 31.
  [Design](qwen9b/dev19-recovery-design.md). Train/dev evidence only; separate
  from the fifty-task test.
- [Dev failure reading and task characteristics](qwen9b/dev19-task-characteristics.md):
  what fills the context at 50% retention, where the rebuild helped, and which
  task properties go with tolerating compression. Offline, seed 17 with the
  replicate seeds beside it.
- [L4 findings](qwen9b/findings.md): the frozen two-task test, train/dev pilots,
  recovery diagnostic and memory qualification.
- [Blackwell findings](qwen9b/blackwell.md): the supplemental three-family train
  grid, recovery diagnostic and dev confirmation.
- [Dev trigger timing](qwen9b/dev19-trigger-timing.md): the single rebuild
  after 1, 2, 6 or 8 tool calls at 50% retention, beside the first study's 4
  and never. One seed, descriptive.
- [Dev retention frontier](qwen9b/dev19-frontier.md): R-KV and AgentKV at 70%
  to 30% retention with and without one rebuild, and the 50% consistency check
  against the first study. One seed.
- [Dev claims review](qwen9b/dev19-claims-review.md): an independent reading of
  which claims the dev records support, and a prior-work check.
- [Dev prompt-rule violations](qwen9b/dev19-instruction-errors.md): which
  system-prompt rules each compressed method breaks, what a rebuild removes
  against its never-rebuild twin, and why StreamingLLM keeps none of the
  prompt. Offline, post hoc.
- [RTX A6000 reference arms](qwen9b/a6000-dev19-core.md): the 19-task
  recovery arms on the second device over three seeds, with paired intervals,
  the rejected-login reading and failures. A repeat on the tasks that produced
  the hypothesis, not a confirmation.
- [One compaction after the whole first turn](qwen9b/a6000-dev19-prefill.md):
  on the second device, compacting the first turn once instead of chunk by
  chunk restores prompt-following and success for AgentKV and R-KV at the
  same retention, and not for StreamingLLM. In-sample tasks, three seeds.
- [RTX A6000 confirmation on 38 new tasks](qwen9b/a6000-dev38-recovery.md):
  the declared confirmation on the second device. All five hypotheses and
  both mechanism hypotheses are confirmed; the recovery arms stay about nine
  points below full cache. New variants of the same 19 task families.
- [RTX A6000 retry curve](qwen9b/a6000-dev19-retry.md): eight independent
  attempts per task and arm at 50% retention, best of k and a self-report
  selector, compared at equal occupied KV. Rebuilding leads retrying at every
  tier with intervals that include zero. In-sample tasks.
- [RTX A6000 controls on the first 19 tasks](qwen9b/a6000-dev19-controls.md):
  pinned prompt, text reminder and symptom-triggered rebuild, the 19-task
  part of the declared analysis, with a confound found in the pinned arm.
  Exploratory.
- [RTX A6000 controls on 57 tasks](qwen9b/a6000-dev57-controls.md): the
  declared analysis of the pinned prompt, text reminder and symptom-triggered
  rebuild over both controls studies, with the second study's execution.
  Exploratory.
- [RTX A6000 at 80% retention](qwen9b/a6000-dev19-retention80.md): AgentKV
  with no rebuild, the fixed rebuild and the symptom-triggered rebuild on the
  first 19 tasks, first-attempt twins and rebuild-or-not choice rules.
  Exploratory.
- [RTX A6000 corrected protected-prompt control](qwen9b/a6000-dev57-prompt-budget.md):
  the declared analysis of a prompt pinned outside the 50% budget, with and
  without a rebuild, against the same entry count with nothing pinned, over
  57 tasks. Exploratory.
- [RTX A6000 eviction schedule on 57 tasks](qwen9b/a6000-dev57-schedule.md):
  the declared analysis of compacting the first turn or every turn once
  after it is read, with and without a rebuild, with the qualification and
  smoke run of its source. Exploratory.
- [RTX A6000 retry portfolios on 38 tasks](qwen9b/a6000-dev38-retry-mix.md):
  the declared analysis of mixing full-cache and rebuilt attempts across
  retries, with a hotter full-cache control. Exploratory.
- [RTX A6000 published schedule on 57 tasks](qwen9b/a6000-dev57-published-schedule.md):
  the declared analysis of AgentKV with the paper's eviction trigger and a
  4,096-entry budget, and of the same budget held at every turn, with the
  entries each arm held and the qualification and smoke run of its source.
  Exploratory.
- [RTX A6000 rebuild or retry on 57 tasks](qwen9b/a6000-dev38-retry-arms.md):
  the declared analysis of one rebuilt attempt against twice as many
  never-rebuild attempts at equal occupied KV, with the 38 confirmation
  tasks on one rented host, its qualification and its measured difference
  from the cluster nodes. Exploratory.
- [Dev confirmation of the policy kept by the A100 search](qwen9b/a100-cap-confirmation.md):
  the kept policy against the baseline at 1,024 entries on the 57 dev tasks,
  one seed: 4 against 2 solved, unresolved. The run at 2,048 entries has no
  data. [Declared design](qwen9b/a100-cap-confirmation-design.md).
- [L4 test50 recovery mirror, fleet group 3](qwen9b/l4-fleet-g3-status-2026-12-08.json):
  R-KV at 50% and 25% and AgentKV at 90% retention under never, fixed and
  dynamic rebuild on the 50 test tasks at three seeds, nine units and 1,350
  cells, all scored. Counts are per seed. The dynamic arm ran on a rented L4
  host; the record states the host of every unit and the measured difference.
  The [partition record](qwen9b/partitions-2026-12-07.json) gives the fleet split.
  Timing per cell is in the [cells export](qwen9b/l4-fleet-g3-cells-2026-12-10.csv):
  one row per cell with each attempt's status and the shared budget used when
  it ended, so the second attempt's value is cumulative. The
  [attempts export](qwen9b/l4-fleet-g3-attempts-2026-12-10.csv) has one row
  per attempt with its component timings. Both come from the scored runs the
  record names by execution digest. The
  [condition summaries](qwen9b/l4-g3-test50/conditions.csv) give latency,
  decoding throughput, estimated FLOPs, memory and recovery cost per condition
  and seed in the group 2 columns, from `comet analyze` on the same runs.
- [L4 full-cache control](qwen9b/l4-fleet-full-control-status-2026-12-08.json):
  the two-attempt full-cache control of that mirror at the same three seeds,
  150 cells, all scored. Authorized by one contributor and not reviewed by
  the team. Its [cells export](qwen9b/l4-fleet-full-control-cells-2026-12-09.csv)
  and [attempts export](qwen9b/l4-fleet-full-control-attempts-2026-12-09.csv)
  have the same columns as the group 3 exports.

## Declared designs

Designs written before their studies ran, with the comparisons and decision
rules they fix. A declaration is not completed-result evidence.

- [Thirty-eight-task dev confirmation design](qwen9b/dev38-recovery-design.md):
  the declared confirmation of the 50% recovery result on the dev tasks the
  first study did not use. A declaration, not completed-result evidence.
- [RTX A6000 dev cohort design](qwen9b/a6000-cohort-design.md): qualification
  of a second device at the 24 GiB cap and the three dev studies declared for
  it. A declaration, not completed-result evidence.
- [Controls for the recovery result](qwen9b/a6000-controls-design.md): the
  decisions on a protected prompt, a text reminder, a symptom-triggered
  rebuild and a held-out run, and the two dev studies declared for the first
  three. A declaration, not completed-result evidence.
- [When to evict](qwen9b/a6000-schedule-design.md): the design of the two
  eviction-schedule studies and the comparisons E1 to E6, declared before
  they ran.
- [Retries that differ](qwen9b/a6000-retry-mix-design.md): the design of the
  retry-curve and temperature-control studies and the comparisons F1 to F6,
  declared before they ran.
- [AgentKV as published](qwen9b/a6000-published-schedule-design.md): the
  design of the study of two arms that follow the paper's eviction trigger
  and entry budget, with the comparisons G1 to G6 and the exact turn lengths
  it rests on, declared before it ran.
- [Retry arms on the 38 confirmation tasks](qwen9b/a6000-dev38-retry-arms-design.md):
  the declared design of the never-rebuild and fixed-rebuild single attempts
  those tasks lack, with all four arms on one rented RTX A6000 host and the
  comparisons R1 to R4, declared before it ran.
- [Policy under a memory cap](qwen9b/a6000-cap-search-design.md): the
  declared benchmark, calibration and decision rule of a measured search on
  87 train tasks for the best policy at a binding entry budget. A search
  design, not completed-result evidence.
- [Policy under a memory cap on the A100 80GB](qwen9b/a100-cap-search-design.md): the
  same search moved to one A100 80GB as its own cohort, with that device's
  [qualification](qwen9b/validation/a100-cap24.json); the first round finished
  on December 7 with one policy kept at one seed, in-sample and unconfirmed.
- [Eviction schedule repeated on the A100 80GB](qwen9b/a100-schedule-design.md):
  the declared replication of the first-turn comparison on that device, five
  arms on the 57 dev tasks; declared, nothing has run.

## Investigations and followups

- [L4 fleet group 2 launch](qwen9b/l4-fleet-g2-launch-2026-12-10.md) records the
  GCP qualification, train pilot and nine frozen configurations for the 50-task study.
- [Group 2 continuation](qwen9b/l4-fleet-g2-continuation-2026-12-11.md) records
  the stalled tool call, recovered cells and external deadline checks.
- [AgentKV 90% investigation](qwen9b/agentkv90-investigation.md): confirmed CUDA
  cascade, retained exception frames, bounded GPU checks and the completed
  five-condition corrective replication. The original 90% collapse did not
  recur; the first illegal-access kernel remains unidentified.
- [Dev recovery followups](qwen9b/dev19-recovery-design.md#status): the seed
  replicate, retention frontier and trigger-timing studies. All three completed
  on November 11 and 12 on node-local storage and are listed above with their
  results; the record preserves the voided launches, a stopped relaunch and the
  storage decision.

These are dated evidence records, not live job status. Invalid launches remain
documented separately and do not enter the completed-study comparisons.

## Validation and artifacts

- [Validation evidence](qwen9b/validation/): live state, memory, AppWorld and
  interruption checks, including the failed Blackwell 21 GiB qualification,
  the RTX A6000 and A100 80GB qualifications at 24 GiB and that of the rented
  RTX A6000 host.
- [Cloud ledger](qwen9b/cloud-ledger.json): the existing spending ceiling and
  unreconciled allowances. These are planning amounts, not billed charges.

Selected figures are kept as PNG and PDF alongside the results. Committed analyses
retain all measured conditions and paired uncertainty; the plotting commands can
regenerate additional views and formats. Historical paths inside saved JSON refer
to the source layout at the recorded revision. The [configuration guide](../../configs/README.md)
identifies the current equivalent configurations.

Completed raw run directories belong in external project storage, with their
manifests, trajectories, scores, environments and diagnostic checkpoints intact.
Temporary logs, duplicate archives, interim exports and execution diaries are
not part of the source tree. Superseded partial results and older tracked records
remain in Git history.

## Historical analysis

- [November 8 midpoint analysis](midpoint-analysis-2026-11-08.md): reproducible
  legacy Qwen3-8B/A6000 evidence, separate from the current Qwen3.5-9B studies.
