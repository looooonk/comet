# Results

The completed Qwen3.5-9B study has two separate hardware cohorts. Both use
AppWorld, paired tasks and offline scoring. Oracle success assumes perfect
selection among attempts; these small samples do not establish a general ranking.

- [L4 findings](qwen9b/findings.md): the frozen two-task test, train/dev pilots,
  recovery diagnostic and memory qualification.
- [Blackwell findings](qwen9b/blackwell.md): the supplemental three-family train
  grid, recovery diagnostic and dev confirmation.
- [Fifty-family study](qwen9b/test50-design.md): the new frozen test expansion
  and its parallel execution design; submission is not completed-result evidence.
- [Fifty-task provisional results](qwen9b/test50-partial.md): 12 fully covered
  conditions, 50 paired tasks per point, with missing comparisons and GPU failures explicit.
- [Nineteen-family dev recovery findings](qwen9b/dev19-recovery.md): the core
  matrix with both recovery policies on every dev family, its seed replicate on
  seeds 29 and 31, and its [design](qwen9b/dev19-recovery-design.md). Train/dev
  evidence only.
- [Dev failure reading and task characteristics](qwen9b/dev19-task-characteristics.md):
  what fills the context at 50% retention, where the rebuild helped, and which
  task properties go with tolerating compression. Offline, seed 17 with the
  replicate seeds beside it.
- [Dev trigger timing](qwen9b/dev19-trigger-timing.md): the single rebuild
  after 1, 2, 6 or 8 tool calls at 50% retention, beside the first study's 4
  and never. One seed, descriptive.
- [Dev retention frontier](qwen9b/dev19-frontier.md): R-KV and AgentKV at 70%
  to 30% retention with and without one rebuild, and the 50% consistency check
  against the first study. One seed.
- [Thirty-eight-task dev confirmation design](qwen9b/dev38-recovery-design.md):
  the declared confirmation of the 50% recovery result on the dev tasks the
  first study did not use. A declaration, not completed-result evidence.
- [Dev claims review](qwen9b/dev19-claims-review.md): an independent reading of
  which claims the dev records support, and a prior-work check.
- [RTX A6000 dev cohort design](qwen9b/a6000-cohort-design.md): qualification
  of a second device at the 24 GiB cap and the three dev studies declared for
  it. A declaration, not completed-result evidence.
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
  Exploratory and not reviewed by the team.
- [RTX A6000 controls on 57 tasks](qwen9b/a6000-dev57-controls.md): the
  declared analysis of the pinned prompt, text reminder and symptom-triggered
  rebuild over both controls studies, with the second study's execution.
  Exploratory and not reviewed by the team.
- [RTX A6000 at 80% retention](qwen9b/a6000-dev19-retention80.md): AgentKV
  with no rebuild, the fixed rebuild and the symptom-triggered rebuild on the
  first 19 tasks, first-attempt twins and rebuild-or-not choice rules.
  Exploratory and not reviewed by the team.
- [RTX A6000 corrected protected-prompt control](qwen9b/a6000-dev57-prompt-budget.md):
  the declared analysis of a prompt pinned outside the 50% budget, with and
  without a rebuild, against the same entry count with nothing pinned, over
  57 tasks. Exploratory and not reviewed by the team.
- [RTX A6000 eviction schedule on 57 tasks](qwen9b/a6000-dev57-schedule.md):
  the declared analysis of compacting the first turn or every turn once
  after it is read, with and without a rebuild, with the qualification and
  smoke run of its source. Exploratory and not reviewed by the team.
- [RTX A6000 retry portfolios on 38 tasks](qwen9b/a6000-dev38-retry-mix.md):
  the declared analysis of mixing full-cache and rebuilt attempts across
  retries, with a hotter full-cache control. Exploratory and not reviewed by
  the team.
- [RTX A6000 rebuild or retry on 57 tasks](qwen9b/a6000-dev38-retry-arms.md):
  the declared analysis of one rebuilt attempt against twice as many
  never-rebuild attempts at equal occupied KV, with the 38 confirmation
  tasks on one rented host, its qualification and its measured difference
  from the cluster nodes. Exploratory and not reviewed by the team.
- [Retry arms on the 38 confirmation tasks](qwen9b/a6000-dev38-retry-arms-design.md):
  the declared design of the never-rebuild and fixed-rebuild single attempts
  those tasks lack, with all four arms on one rented RTX A6000 host and the
  comparisons R1 to R4, declared before it ran.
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
- [Dev confirmation of the policy kept by the A100 search](qwen9b/a100-cap-confirmation.md):
  the kept policy against the baseline at 1,024 entries on the 57 dev tasks,
  one seed: 4 against 2 solved, unresolved. The run at 2,048 entries has no
  data. [Declared design](qwen9b/a100-cap-confirmation-design.md).
- [Controls for the recovery result](qwen9b/a6000-controls-design.md): the
  decisions on a protected prompt, a text reminder, a symptom-triggered
  rebuild and a held-out run, and the two dev studies declared for the first
  three. A declaration, not completed-result evidence.
- [Validation evidence](qwen9b/validation/): live state, memory, AppWorld and
  interruption checks, including the failed Blackwell 21 GiB qualification and
  the RTX A6000 qualification at 24 GiB.
- [Cloud ledger](qwen9b/cloud-ledger.json): the existing spending ceiling and
  unreconciled allowances. These are planning amounts, not billed charges.

Selected figures are kept as PNG and PDF alongside the results. Full analyses
retain all measured conditions and paired uncertainty; the plotting commands can
regenerate additional views and formats. Historical paths inside saved JSON refer
to the source layout at the recorded revision. The [configuration guide](../../configs/README.md)
identifies the current equivalent configurations.

Completed raw run directories belong in external project storage, with their
manifests, trajectories, scores, environments and diagnostic checkpoints intact.
Temporary logs, duplicate archives, interim exports and execution diaries are
not part of the source tree. Older tracked records remain in Git history.
