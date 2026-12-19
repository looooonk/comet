# COMET: Eviction Timing and KV Cache Recovery for Tool-Using Agents

> **Course:** COMS E6998 008 Scaling LLMs: Systems, Optimization, and Emerging Paradigms, Columbia University
> **Semester:** Fall 2026
> **Instructor:** Dr. Kaoutar El Maghraoui

How should an AI agent spend limited time and memory: remembering more, trying
again, or recovering information it has discarded? COMET measures that
trade-off for Qwen3.5-9B on AppWorld, a benchmark of tasks that require an
agent to use apps and tools.

## Start here

- [Full results](experiments/results.md) and [study index](experiments/README.md)
- [Reproduce the experiments](experiments/reproduce.md)
- [Final presentation](https://docs.google.com/presentation/d/14JWwgxJZwaVS-ETwVL1zq35MbbZdZJuAoa0GDf3SMpI/edit)
- [Original proposal](documents/proposal.pdf)

## Methods and setup

| Selector | What it keeps |
| --- | --- |
| Full KV (baseline) | Every attention KV entry; no eviction or rebuild. |
| StreamingLLM | The first 16 entries and the newest entries within the budget. |
| R-KV | Entries scored by recent queries, with a penalty for redundancy. |
| AgentKV | Entries scored using queries from the prompt, reasoning, tool-call, and tool-response phases. |

All three selectors use the same Transformers backend and Qwen3.5-9B in BF16. The main L4 experiments use 50 held-out AppWorld tasks, seeds 17/29/31, four retention levels (25/50/75/90%), and three recovery policies: Never, Fixed@4, and Dynamic (at least 3 tool calls **and** 6,144 context tokens). That is **36 conditions and 5,400 cells**, plus a separate 150-cell full-cache control.

A rebuild rereads the transcript within the same attempt and reapplies the same retention rule, without replaying tools. A retry starts from the original task state. Up to two attempts, including tools and rebuilding, share 120 seconds per cell. The context limit is 16,384 tokens and the L4 device-memory cap is 21 GiB. AppWorld judges the final app state offline. First-attempt success counts the initial try; either-attempt (oracle) success credits either try and assumes perfect selection.

See the [technical background](documents/taxonomy.md), [runtime and configuration pins](dependencies.lock.json), and [full methods, results, and compute accounting](experiments/results.md) for details.

## Results

| Finding | Result | Evidence |
| --- | --- | --- |
| Recovery at half retention | AgentKV solved **16/150** without rebuilding, **29/150** with Fixed@4, and **31/150** with Dynamic. On first attempts the counts were 16, 27, and 31. The data do not establish a winner between triggers. | [Held-out L4 grid](experiments/results.md#recovery-on-held-out-tasks-l4-50-test-tasks-three-seeds) |
| Earlier recovery | Fixed@2 reached **45/150** for AgentKV at 50% retention. The full-cache control solved **36/150**. The settings ran on different hosts, so the comparison does not isolate the trigger or compression. | [Fixed@2 follow-up](experiments/results.md#rebuilding-earlier-l4-rebuild-after-2-tool-calls) |
| When eviction begins | On 38 development variants, deferring eviction until after the full prompt raised success without rebuilding from **18/114 to 46/114**. Under the deferred schedule, a later rebuild gave no clear additional gain. | [Eviction-schedule study](documents/records/qwen9b/a6000-dev57-schedule.md) |
| Longer deadline | With Fixed@2 and 1,800 seconds, AgentKV 50% rose **45→69** and StreamingLLM 90% rose **3→31** out of 150. Compare each method only with its own shorter-budget run. | [Longer-deadline follow-up](experiments/results.md#raising-the-budget-l4-1800-seconds) |

The most useful result is that **when the first eviction happens can matter more than rebuilding later**. The rebuild still needs GPU headroom for the full cache and temporary workspace. Ordinary decoding uses the smaller retained KV cache, but the current implementation has not shown that recovery fits on a GPU sized only for the compressed cache. The dev finding is not a held-out replication.

## Repository layout

| Path | Start here for |
| --- | --- |
| [src/comet/](src/comet/) | The shared runner, [inference engines](src/comet/engine/), [recovery policies](src/comet/policies.py), and [analysis](src/comet/analysis/). |
| [configs/](configs/) | Versioned configurations; the [run map](experiments/README.md#l4-run-map) identifies the ones used for the main result. |
| [scripts/](scripts/) and [infra/](infra/) | Setup, experiment launchers, and GPU environments. |
| [tests/](tests/) | Budget, cache, recovery, evaluation, and other regression checks. |
| [experiments/](experiments/) | Study index, detailed comparisons, and reproduction steps. |
| [documents/records/](documents/records/) | Recorded outcomes, timing exports, and figures. |

## Reproduce

Start with [Reproduce COMET](experiments/reproduce.md). It separates a GPU rerun from offline figure regeneration. To inspect the main result without a GPU, start with the [36-condition CSV](documents/records/qwen9b/l4-g2-test50/team-grid.csv) or the [published plots and plotting instructions](documents/records/qwen9b/figures/presentation/README.md).

## Team

- **Team ID:** T05
- **Theme:** own theme: KV cache compression against test-time compute for
  agents, combining week 6 (KV cache compression), week 10 (test-time compute)
  and week 11 (agent systems and their cost)
- **Members:**
  - Yihan Bai (yb2643, GitHub: @GordonBai)
  - Henry He (sh4421, GitHub: @HenryWashuHe)
  - Yenna Hwang (th3213, GitHub: @looooonk)
  - Shangchen (Chad) Cai (sc5386, GitHub: @sc5386)

### Contribution statements

- **Yihan Bai:** Ran AgentKV trials and analyzed failed tool calls.
- **Henry He:** Tested eviction schedules and ran the full-cache control.
- **Yenna Hwang:** Built the inference pipeline and combined the L4 results.
- **Shangchen (Chad) Cai:** Tested recovery after two calls across all three
  methods.

## AI tool use

We used coding agents for implementation and experiment monitoring. [AGENTS.md](AGENTS.md)
holds the rules those agents work under.

| Tool | What we used it for | Where | How we checked it |
| --- | --- | --- | --- |
| Claude and Codex | Helping with coding and with monitoring experiments | `src/comet/`, `scripts/`, `infra/` and the run records under `documents/records/` | Members reviewed the code and its behavior; unit tests and CI; a qualification run on each host before its tasks; scoring offline by the pinned evaluator |

## License and citation

Released under the MIT License. See [`LICENSE`](LICENSE). Qwen3.5-9B,
AppWorld and the AgentKV selectors are not part of this repository and keep
their own licenses.

```bibtex
@misc{t052026sllm,
  title  = {COMET: Eviction Timing and KV Cache Recovery for Tool-Using Agents},
  author = {Cai, Shangchen and Bai, Yihan and He, Henry and Hwang, Yenna},
  year   = {2026},
  note   = {SLLM Fall 2026 Final Project, Columbia University},
  url    = {https://github.com/looooonk/comet}
}
```
