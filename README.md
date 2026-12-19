# SLLM Final Project: COMET — Co-Optimizing Memory Efficiency and Test-Time Compute

> **Course:** COMS E6998 008 Scaling LLMs: Systems, Optimization, and Emerging Paradigms, Columbia University<br>
> **Semester:** Fall 2026<br>
> **Instructor:** Dr. Kaoutar El Maghraoui

---

## Team

- **Team ID:** T05
- **Theme:** Own theme — KV cache compression and test-time compute for agents
- **Members:**
  - Yihan Bai (yb2643, GitHub: [@GordonBai](https://github.com/GordonBai))
  - Henry He (sh4421, GitHub: [@HenryWashuHe](https://github.com/HenryWashuHe))
  - Yenna Hwang (th3213, GitHub: [@looooonk](https://github.com/looooonk))
  - Shangchen (Chad) Cai (sc5386, GitHub: [@sc5386](https://github.com/sc5386))

### Contribution statements

All four authors designed the study and wrote the paper.

- **Yihan Bai:** Ran AgentKV at 25–75% retention and analyzed tool failures.
- **Henry He:** Ran AgentKV at 90%, R-KV at 25–50%, the full-cache control, and the development studies of trigger timing and eviction schedules.
- **Yenna Hwang:** Built the inference, evaluation, and analysis pipelines, ran StreamingLLM at 25% and R-KV at 75–90%, and combined the L4 results.
- **Shangchen Cai:** Built the infrastructure for StreamingLLM at 50–90% retention, ran those experiments, and conducted the Fixed@2 and longer-deadline studies.

## Links

| Item | Link |
| --- | --- |
| Repository | [github.com/looooonk/comet](https://github.com/looooonk/comet) |
| Final paper | [`T05_SLLM_Final_Paper.pdf`](deliverables/T05_SLLM_Final_Paper.pdf) |
| Final presentation | [`T05_SLLM_Final_Presentation.pdf`](deliverables/T05_SLLM_Final_Presentation.pdf) |
| Experiment tracking | [Study ledger](experiments/README.md) · [Run records](documents/records/) · [Results and figures](documents/results.md) |

---

## 1. Theme and questions

An agent’s key-value (KV) cache grows as tools return more information. Compression can discard facts needed later. Under a fixed deadline, when should the agent rebuild its cache from the transcript, and when should it save time for a retry?

**Changes since the [proposal](documents/proposal.pdf):** Qwen3-8B solved no [pilot tasks](experiments/legacy.md#corrected-appworld-scoring-and-prompt-comparison), so we adopted Qwen3.5-9B and Transformers for recurrent state support. Limited A100 availability led us to qualify other GPUs.

## 2. Map of the field

| Category | Problem it addresses | [Core papers](documents/taxonomy.md) |
| --- | --- | --- |
| Position | Bound the cache as context grows | StreamingLLM |
| Content | Keep useful entries while removing redundant ones | H₂O, SnapKV, R-KV |
| Interaction phase | Preserve facts across tool calls | AgentKV |
| Quantization and allocation | Reduce storage per entry or wasted memory | KIVI, PagedAttention |
| Recovery | Restore access to previously evicted information | RepairKV, Penelope |

## 3. Methods and setup

| Method | Category | Why we chose it | Implementation and version |
| --- | --- | --- | --- |
| Full KV (baseline) | No eviction | Retain all history | Transformers 5.22.2 |
| StreamingLLM | Position | Test sinks and a recent window | Mini-SGLang selector `254c57b` |
| R-KV | Attention and redundancy | Favor distinct, useful keys | Mini-SGLang selector `254c57b` |
| AgentKV | Interaction phase | Use queries from all four agent phases | Mini-SGLang selector `254c57b` |

- **Model:** [Qwen3.5-9B](dependencies.lock.json), BF16.
- **Data:** 50 held-out AppWorld 0.2.0 `test_normal` tasks, one per family. See [licenses](#9-license-and-citation).
- **Software:** [Transformers 5.22.2 and PyTorch 2.9.1](documents/hybrid-backend.md) for all methods.
- **Hardware:** One NVIDIA L4 per worker, 21 GiB peak memory cap.
- **Fixed settings:** Batch size one, 16,384-token context, up to two attempts sharing 120 seconds.
- **Samples and seeds:** Seeds 17, 29 and 31. Four retention levels (25/50/75/90%) and three policies give 5,400 task–condition–seed cells plus 150 controls.
- **Metrics:** First-attempt and oracle success rates, latency, throughput, memory, estimated FLOPs and recovery cost.
- **Compute used:** [176.49 GPU-hours](documents/compute.md) of charged task time for the main L4 comparison.

## 4. Results

**First-attempt / oracle success rates** across 150 task–seed pairs at 50% retention (full KV at 100%). A rebuild rereads the transcript and reapplies eviction without replaying tools. Fixed@4 triggers after four calls. Dynamic requires ≥3 tool calls and ≥6,144 context tokens.

| Method | Never | Fixed@4 | Dynamic | Source |
| --- | ---: | ---: | ---: | --- |
| Full KV | 20.7% / 24.0% | — | — | [Control](documents/records/qwen9b/l4-fleet-full-control-cells-2026-12-09.csv) |
| StreamingLLM | 0.0% / 0.0% | 0.0% / 0.0% | 0.0% / 0.0% | [Group 1](documents/records/qwen9b/l4-fleet-g1-cells-2026-12-09.csv) |
| R-KV | 0.0% / 0.0% | 2.7% / 2.7% | 2.0% / 3.3% | [Group 3](documents/records/qwen9b/l4-fleet-g3-cells-2026-12-10.csv) |
| AgentKV | 10.7% / 10.7% | 18.0% / 19.3% | 20.7% / 20.7% | [Group 4](documents/records/qwen9b/l4-g4-test50/cells.csv) |

**How we measured:** After warm-up, generation, tools, rebuilds and retries share the deadline. AppWorld scores offline. Oracle success counts a pair if either attempt passes, assuming perfect selection. We [bootstrap tasks](documents/records/qwen9b/l4-g4-test50/README.md) with all seeds together.

**Quality check:** [Top-10 token overlap](documents/results.md#measurement-and-quality-checks) with plain Transformers was 80%, above the 70% threshold.

**[Compared with the papers](documents/results.md#comparison-with-published-results):** As in the AgentKV paper, AgentKV scored higher than R-KV. R-KV retained nearly full accuracy on math tasks with 10% of the cache. In our main grid it reached at most 3.3% oracle success at 50% retention. A tool call may require an identifier seen only once.

**Main finding:** Dynamic recovery nearly doubled both first-attempt and oracle success for AgentKV (10.7% to 20.7%) on the same host. Its oracle advantage over Fixed@4 was inconclusive (+1.3 percentage points, 95% CI −3.3 to +6.0).

## 5. Discussion

Rebuilding costs time and temporarily requires the full cache. The full-cache control and AgentKV 50% ran on different hosts. In a [separate RTX A6000 study](documents/records/qwen9b/a6000-dev57-schedule.md) on 38 development variants, delaying eviction until the whole prompt was read raised oracle success from 15.8% to 40.4% without rebuilding and reduced mean peak KV memory by 20%. See [full results and limitations](documents/results.md).

## 6. Repository layout

```text
.
├── requirements.txt     # Pinned hybrid dependencies
├── configs/             # Versioned experiments and seeds
├── scripts/             # Setup, downloads and launchers
├── src/comet/           # Execution, scoring and analysis
├── tests/               # Regression and integration checks
├── experiments/         # Study ledger
├── documents/           # Reproduction, results, records and figures
└── deliverables/        # Final paper and presentation
```

## 7. How to reproduce

**Main result:** Check the compressed rows in Section 4 without a GPU.

```bash
git clone https://github.com/looooonk/comet.git
cd comet
# Method, policy, first-attempt rate, oracle rate
awk -F, '$3 == 50 {printf "%s %s %.1f%% %.1f%%\n", $2, $4, 100*$6/$5, 100*$7/$5}' documents/records/qwen9b/l4-g2-test50/team-grid.csv
```

**Requirements:** Linux x86_64, Python 3.12, uv 0.13.0, CUDA 12.x and one NVIDIA L4. The [GPU guide](documents/reproduce.md#set-up-one-nvidia-l4) covers AgentKV and full cache (about 46 hours of task time) and the remaining methods.

**Large files and checkpoints:** Setup downloads weights and data. [Recompute the headline and baseline](documents/reproduce.md#check-the-headline-without-a-gpu) from committed records with Python 3.

## 8. AI tool use

| Tool | What we used it for | Where | How we checked it |
| --- | --- | --- | --- |
| Claude and Codex | Coding, monitoring, analysis, figures and editing. Claude also reviewed drafts. | `src/comet/`, `scripts/`, `infra/`, docs and paper | Automated tests, host qualification and author review of code, results and drafts |

## 9. License and citation

COMET is released under the [MIT License](LICENSE). [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) uses Apache-2.0. [AppWorld](https://github.com/StonyBrookNLP/appworld#-license) uses Apache-2.0 and requires encryption when publicly redistributing protected content or its derivatives.

```bibtex
@misc{t052026sllm,
  title  = {COMET: Co-Optimizing Memory Efficiency and Test-Time Compute},
  author = {Cai, Shangchen and Bai, Yihan and He, Henry and Hwang, Yenna},
  year   = {2026},
  note   = {SLLM Fall 2026 Final Project, Columbia University},
  url    = {https://github.com/looooonk/comet}
}
```
