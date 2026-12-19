# COMET: Co-Optimizing Memory Efficiency and Test-Time Compute

**Team T05** · COMS E6998 008 Scaling LLMs · Columbia University · Fall 2026 · Dr. Kaoutar El Maghraoui

**Own theme** · KV cache compression, test-time compute and the cost of tool-using agents

[Presentation (PDF)](deliverables/T05_SLLM_Final_Presentation.pdf) · [Results and figures](documents/results.md) · [Reproduce](documents/reproduce.md) · [GPU accounting](documents/compute.md) · [Experiment ledger](experiments/README.md)

A tool-using agent may discard a calendar event ID before it knows which
meeting to edit. Should it spend part of its deadline rereading the transcript,
or save that time for a fresh attempt? COMET studies how that choice affects
task success as the agent’s history grows and GPU memory stays fixed.

## Main result

With **AgentKV at 50% retention**, allowing one rebuild nearly doubled success on
50 held-out AppWorld tasks. All three policies ran on the same L4 host with
seeds 17, 29 and 31. Success counts are out of 150 task–seed pairs.

| Rebuild policy | First attempt | Either attempt | Either-attempt change vs. Never, points (95% CI) |
| --- | ---: | ---: | ---: |
| Never | 16 | 16 | Reference |
| Fixed after 4 tool calls | 27 | 29 | +8.7 [2.7, 15.3] |
| Dynamic after ≥3 calls and ≥6,144 tokens | 31 | 31 | +10.0 [4.7, 16.0] |

Either-attempt success assumes perfect selection. The [paired task bootstrap](documents/records/qwen9b/l4-g4-test50/README.md)
leaves the difference between triggers unresolved. Full KV solved 31 pairs
on the first attempt and 36 overall on another host.

On an RTX A6000, delaying the first eviction until the entire prompt had been
read raised success on 38 development variants **from 18/114 to 46/114** without a rebuild.
[That separate study](documents/records/qwen9b/a6000-dev57-schedule.md) suggests
that preserving instructions early can matter more than recovering them later.

## What we compared

| Method | What it keeps | Why include it |
| --- | --- | --- |
| Full KV | Every attention key and value | Reference without eviction or rebuilding |
| StreamingLLM | First 16 entries and the most recent entries that fit | Tests how far position alone goes |
| R-KV | Keys that recent queries attend to, with a redundancy penalty | Tests whether removing similar entries preserves more useful history |
| AgentKV | Entries scored by prompt, reasoning, tool-call and tool-response queries | Tests whether the phase of an interaction helps identify useful history |

The [literature map](documents/taxonomy.md) places these selectors alongside
attention-based eviction (H₂O and SnapKV), quantization (KIVI) and retrieval
(RepairKV). [Published comparisons](documents/results.md#comparison-with-published-results)
explain why reasoning accuracy and long-stream stability can differ from
task success under a deadline.

The main grid crosses all three selectors with 25%, 50%, 75% and 90% retention
and the three policies above. Each task–condition–seed combination is one cell.
The 5,400 compressed cells and 150 full-cache controls all use Qwen3.5-9B in BF16, Transformers 5.22.2, one NVIDIA L4, batch size one,
a 16,384-token context and a 21 GiB cap. Up to two sequential attempts share 120 seconds.
A rebuild rereads the transcript and reapplies eviction without replaying tools.
It must fit under the same cap. AppWorld scores saved outcomes offline.

**Changes since the [proposal](documents/proposal.pdf).** Qwen3-8B solved
[none of the pilot tasks](experiments/legacy.md#corrected-appworld-scoring-and-prompt-comparison).
We switched to Qwen3.5-9B and a [Transformers backend](documents/hybrid-backend.md)
to preserve its recurrent state, keeping Mini-SGLang's selectors. Limited A100 availability
led us to qualify other GPUs and report each hardware cohort separately.

## Reproduce

[Check the counts in seconds or rerun on an L4](documents/reproduce.md).
The [task-level exports](experiments/README.md#l4-run-map) support an offline
recount with Python 3. For a fresh run, follow the [L4 setup](documents/reproduce.md#set-up-one-nvidia-l4)
and use the [group 4 launcher](infra/gcp/run_agentkv_g4.sh) for the three
AgentKV policies. The main comparison including full cache used
[176.49 GPU-hours of charged task time](documents/compute.md).

[Configuration files](configs/qwen9b/l4/) feed the [shared runner](src/comet/runner.py)
through [launch scripts](scripts/). [Tests](tests/) cover state, budgets and
evaluation. [Run records](documents/records/) contain the source tables and figures.

## Team and contributions

All four authors designed the study and wrote the paper.

- **Shangchen (Chad) Cai** (sc5386, [@sc5386](https://github.com/sc5386)) built the infrastructure for StreamingLLM at 50–90% retention, ran those experiments, and conducted the Fixed@2 and longer-deadline studies.
- **Yihan Bai** (yb2643, [@GordonBai](https://github.com/GordonBai)) ran AgentKV at 25–75% retention and analyzed tool failures.
- **Henry He** (sh4421, [@HenryWashuHe](https://github.com/HenryWashuHe)) ran AgentKV at 90%, R-KV at 25–50%, the full-cache control, and the development studies of trigger timing and eviction schedules.
- **Yenna Hwang** (th3213, [@looooonk](https://github.com/looooonk)) built the inference, evaluation, and analysis pipelines, ran StreamingLLM at 25% and R-KV at 75–90%, and combined the L4 results.

## AI tool use

We used Claude and Codex to help write code, monitor experiments, analyze results,
prepare figures, and edit the manuscript. Claude independently reviewed successive
drafts. We checked the implementation with automated tests and qualification runs
on each host. The authors reviewed the analysis and take responsibility for the paper.

## License and citation

COMET uses the [MIT License](LICENSE). The [Qwen3.5-9B checkpoint](https://huggingface.co/Qwen/Qwen3.5-9B)
uses Apache-2.0. [AppWorld](https://github.com/StonyBrookNLP/appworld#-license)
uses Apache-2.0 with an additional encrypted redistribution requirement for
protected content and derivatives. Setup downloads these assets separately.

```bibtex
@misc{t052026sllm,
  title  = {COMET: Co-Optimizing Memory Efficiency and Test-Time Compute},
  author = {Cai, Shangchen and Bai, Yihan and He, Henry and Hwang, Yenna},
  year   = {2026},
  note   = {SLLM Fall 2026 Final Project, Columbia University},
  url    = {https://github.com/looooonk/comet}
}
```
