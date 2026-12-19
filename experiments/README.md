# Experiment ledger

[Main results and plots](../documents/results.md) · [Reproduce](../documents/reproduce.md) · [GPU accounting](../documents/compute.md)

This ledger links each study to its settings, measurements and limitations.
The dated records preserve the original protocols and failures. Only the
executions listed in the [compute table](../documents/compute.md) contribute
to the documented GPU-hour total.

## Browse the studies

Counts below are task/condition/seed **cells**, not independent samples. A cell
can contain multiple attempts. Success rates below are oracle rates (at least
one passing attempt). All current studies use Qwen3.5-9B; the legacy
entry is explicitly separate. Blackwell means one NVIDIA RTX PRO 6000 Blackwell
Server Edition per worker.

| Entry | Evidence and status | Coverage | Main observation |
| --- | --- | --- | --- |
| [L4 recovery grid](../documents/results.md#recovery-on-held-out-tasks-l4-50-test-tasks-three-seeds) | Completed and scored; test; L4, 21 GiB, four groups | 50 tasks, 36 conditions, 3 seeds; 5,400 cells, and a 150-cell full-cache control | At 50% retention, AgentKV reached 10.7% with Never, 19.3% with Fixed@4 and 20.7% with Dynamic. Full cache reached 24.0% on another machine. |
| [L4 rebuild after 2 calls](../documents/results.md#rebuilding-earlier-l4-rebuild-after-2-tool-calls) | Completed and scored; test; L4, one host per method | 50 tasks, 12 conditions, 3 seeds; 1,800 cells | At 50% retention, AgentKV reached 30.0% with Fixed@2 versus 19.3% with Fixed@4 on a different host. |
| [L4 at 1,800 seconds](../documents/results.md#raising-the-budget-l4-1800-seconds) | Completed and scored; test; L4 | 50 tasks, 2 conditions, 3 seeds; 300 cells | AgentKV at 50% retention rose from 30.0% to 46.0% and StreamingLLM at 90% from 2.0% to 20.7%. |
| [A6000 test mirror](../documents/results.md#the-a6000-mirror-cluster-rtx-a6000-50-test-tasks-three-seeds) | Executed; 8,250 of 8,550 cells scored after two scoring repairs; test; RTX A6000, 24 GiB | 50 tasks, 57 conditions, 3 seeds; oracle counts only | At 50% retention, AgentKV reached 19.3% with Never, 27.3% with Fixed@4 and 26.0% with Dynamic. Six condition–seed combinations are missing. |
| [A6000 confirmation of recovery](../documents/records/qwen9b/a6000-dev38-recovery.md) | Completed and scored; dev; RTX A6000, 24 GiB; declared before it ran | 38 new tasks, 4 conditions, 3 seeds; 456 cells | At 50% retention, AgentKV reached 15.8% with Never, 27.2% with Fixed@4 and 28.1% with Dynamic. Full cache reached 36.8%. Variants share the original 19 dev families. |
| [A6000 eviction schedule](../documents/records/qwen9b/a6000-dev57-schedule.md) | Completed and scored; dev; exploratory | 57 tasks, 3 seeds; 570 cells | Without recovery, deferring eviction until the end of the prompt raised success from 15.8% to 40.4% on the 38 new variants. |
| [Other A6000 and A100 dev studies](../documents/records/README.md#completed-studies) | Completed and scored unless the record says otherwise; dev; exploratory | Controls, protected prompt, published schedule, retry arms and portfolios, 80% retention, A100 cap confirmation | One rebuilt attempt against two never-rebuild attempts at equal KV is unresolved. |
| [Fifty-task compression study](test50-compression.md) | Completed and scored; test; Blackwell, 24 GiB | 50 families, 26 conditions, 1 seed; 1,300 cells | R-KV at 70% and 80% retention reached 30.0% versus 28.0% for full cache with two attempts. The interval includes zero. CUDA failures affected AgentKV at 90%. |
| [Nineteen-family recovery study](dev19-recovery.md) | Completed and scored; dev; Blackwell, 24 GiB | 19 families, 29 conditions, 1 seed; 551 cells | At 50% retention, AgentKV reached 15.8% without recovery and 36.8% with Fixed@4 in this preliminary study. |
| [Blackwell train and dev pilots](blackwell-pilots.md) | Completed and scored; pilot and checkpoint diagnostic | 78 fine-grid cells, 84 diagnostic branches, 14 dev cells | Recovery can help or harm; pilot samples are too small for a general ranking. |
| [L4 studies](l4-studies.md) | Completed and scored; capability, train/dev, diagnostic and small test; 21 GiB | 68 frozen-test cells on 2 families; 109 cells across 6 preceding runs | Selective recovery gains and losses; all test successes concern one family. |
| [Qualifications](qualification.md) | Integration and capacity evidence; includes failed checks | A6000, L4 and Blackwell, each with its own scope | KV reduction does not imply equivalent total-VRAM reduction. |
| [Investigations and followups](followups.md) | Corrective replication and three dev follow-ups completed after earlier voided launches | 250 corrective test cells, 1,102 seed, 399 frontier and 152 trigger cells | At 90% retention, AgentKV reached 20.0% with no CUDA errors in the corrective study. |
| [Legacy midpoint studies](legacy.md) | Historical Qwen3-8B/A6000 and separate exploratory evidence | Fixed-history benchmark and corrected AppWorld pilots | Preserved for provenance; superseded as the current research direction. |

Start with the L4 recovery grid and the eviction-schedule study for the main
findings. The first seven rows link to result tables and records. Each of the
seven older entries below them has its own page with the complete
condition-level success table, figures, settings, failures and evidence links.
Use the [reproducibility guide](reproducibility.md) to interpret metrics, recover
the exact execution conditions, or regenerate an analysis or figure.

## L4 run map

Every group covers 1,350 cells: three selector/retention settings × three
policies × three seeds × 50 held-out tasks. The same 50 tasks and seeds
(17, 29, 31) are used throughout.

| Group | Coverage | Cell export |
| --- | --- | --- |
| 1 | StreamingLLM 50%, 75%, 90% | [CSV](../documents/records/qwen9b/l4-fleet-g1-cells-2026-12-09.csv) |
| 2 | StreamingLLM 25%; R-KV 75%, 90% | [CSV](../documents/records/qwen9b/l4-g2-test50/cells.csv) |
| 3 | R-KV 25%, 50%; AgentKV 90% | [CSV](../documents/records/qwen9b/l4-fleet-g3-cells-2026-12-10.csv) |
| 4 | AgentKV 25%, 50%, 75% | [CSV](../documents/records/qwen9b/l4-g4-test50/cells.csv) |
| Control | Full KV, no rebuild (150 cells) | [CSV](../documents/records/qwen9b/l4-fleet-full-control-cells-2026-12-09.csv) |

Under [configs/qwen9b/l4](../configs/qwen9b/l4/), groups 2, 3 and the control
have frozen inputs. Groups 1 and 4 use [prepared inputs](../configs/qwen9b/l4/prepared/)
and a matching train pilot. The [rerun guide](../documents/reproduce.md#complete-the-36-condition-grid)
shows the freeze and launch steps. The group 3 Dynamic runs moved to another
host. Full cache shared the group 3 Never and Fixed@4 host.
For pooled counts across the paired seeds within a condition, use the
[team grid](../documents/records/qwen9b/l4-g2-test50/team-grid.csv).
For Fixed@2 and 1,800 seconds, see the [follow-up guide](../documents/followups.md).

## How this relates to the repository

| Location | Responsibility |
| --- | --- |
| `experiments/` | Curated explanations, study index, comparison boundaries and reproducibility map |
| [`configs/`](../configs/README.md) | Executable, versioned study declarations and frozen task/condition settings |
| [`documents/records/`](../documents/records/README.md) | Dated evidence, compact analyses, artifact identities and canonical figures |
| [`documents/experiments.md`](../documents/experiments.md) | Shared execution, evaluation, resume and analysis workflow |
| External project storage | Complete manifests, raw transcripts, actions, saved environments, checkpoints and scores |

Figures are embedded from their canonical locations in `documents/records/`,
so this ledger does not create duplicate image or analysis exports. It is
readable in a local Markdown viewer or on GitHub. Fresh runs need the pinned runtime, model and benchmark.
Rescoring historical attempts also requires the original saved environments.
The portable artifact IDs identify those bundles without exposing raw data.

## Occasional synchronization

1. Read changes to the configurations, research contract and evidence records
   since the last sync. Check both completed studies and unsuccessful launches.
2. Update the relevant entry using saved results. Preserve the original cohort
   when a correction or replication introduces a new source or execution setting.
   Keep unscored, voided, failed-qualification and unexecuted work explicit.
3. Reconcile task, seed, condition, cell and attempt counts with the source
   summaries. Keep first-attempt and oracle success separate, retain failures,
   and attach uncertainty and material confounds to the interpretation.
4. Link the versioned configuration, source/runtime provenance, raw artifact
   inventory and canonical figures. Record missing evidence as missing; do not
   fill it with estimates or infer completion from a job submission.
5. Check local links, figures and table values, then update the sync date and
   source revision here. Commit the ledger alongside the evidence it summarizes
   when practical. Updating the ledger never requires launching new experiments.

Use the [entry template](entry-template.md) for new studies. One entry can group
closely related pilots if each run retains its own settings, identity and result.
Do not combine hardware cohorts, train/dev/test stages, checkpoint branches and
fresh starts, or original and corrective runs into one score.
