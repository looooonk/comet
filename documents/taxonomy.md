# How an agent can keep or recover earlier information

[Main results](results.md) · [Comparison with published numbers](results.md#comparison-with-published-results) · [Backend and selector versions](hybrid-backend.md)

An agent may need an exact identifier many turns after a tool returned it.
The methods below differ in what evidence they use to keep it, how much
memory it occupies, and whether a later query can bring it back.

| Problem | Representative papers | Implication for tool use |
| --- | --- | --- |
| Bound the cache using position | [StreamingLLM](https://arxiv.org/abs/2309.17453) | Attention sinks and a recent window leave a gap where an earlier tool result can disappear. |
| Predict which entries will matter | [H₂O](https://arxiv.org/abs/2306.14048), [SnapKV](https://arxiv.org/abs/2404.14469) | Past attention or queries near the end of a prompt can miss facts whose relevance becomes clear only later. |
| Avoid redundant entries | [R-KV](https://arxiv.org/abs/2505.24133) | Penalizing similar keys can free space for distinct facts. The scoring itself costs time. |
| Account for how agents alternate between actions and observations | [AgentKV](https://arxiv.org/abs/2609.14872) | Queries from several phases can give weight to earlier instructions even after a long tool response. |
| Store more history per byte | [KIVI](https://arxiv.org/abs/2402.02750), [PagedAttention](https://arxiv.org/abs/2309.06180) | Quantization changes numerical precision. Paged allocation reduces waste and supports sharing. Both can keep all positions accessible. |
| Restore access after eviction | [RepairKV](https://openreview.net/pdf/b409204ee8a70b5cd1e33e733d2eb3c77f591bc4.pdf), [Penelope](https://arxiv.org/abs/2611.00391) | A system can retrieve offloaded entries or recompute missing history when a request returns. |
| Allocate extra inference time | [Snell et al.](https://arxiv.org/abs/2408.03314) | Spending more time on one trajectory leaves less for independent attempts. |

## What COMET varies

We chose StreamingLLM, R-KV and AgentKV to compare position, content and
interaction phase under the same precision, entry budget and execution path.
The [shared backend](hybrid-backend.md) uses selectors from Mini-SGLang at
`254c57b`, with bounded-workspace R-KV scoring. Full KV disables eviction and
recovery. A rebuild reads the raw history again, recomputes attention and
recurrent state, then applies the same selector. A retry resets the task.

The [main L4 grid](../experiments/README.md#l4-run-map) has **36 conditions**.
Each of the three selectors retains 25%, 50%, 75% or 90% of attention KV under
Never, Fixed@4 or Dynamic. A separate full-cache control gives 37 conditions
in total. Each uses 50 tasks and three seeds. Fixed@2 and 1,800-second runs
are [separate follow-ups](followups.md).

Retention counts KV entries against the full-cache logical history at the same
step. Mandatory entries, rounding and physical ownership are documented in
[engine accounting](reference/engine.md). Occupied KV, reserved pool capacity and total
VRAM are separate measurements. Selection costs and independently
evolving trajectories can offset any speed gain from a smaller cache.

Recovery rebuilds the current raw token transcript and reapplies retention. It
does not replay tools, undo environment effects, summarize text or restart the
task. Each attempt can admit at most one rebuild. Fixed and dynamic triggers use
the observable counts defined in [the workflow](experiments.md); the dynamic
policy chooses when to rebuild, not a new retention setting or attempt ceiling.

## Earlier checkpoint and development studies

The [earlier development design](records/qwen9b/dev19-recovery.md) used
25%, 50% and 80% retention. The [checkpoint diagnostic](../experiments/blackwell-pilots.md)
has **28 conditions** with one full-cache reference and
three methods times three retentions times three policies. Every branch starts
from the same saved agent, environment, KV and random state, then evolves
independently. The fresh-start evaluation has **29 conditions** with two full-cache
attempt controls and those 27 compressed conditions. All attempts in one
task/configuration/seed cell share its time budget and memory cap. N is an upper
limit. All attempts draw from one shared deadline.

The primary success measure is the fraction of tasks solved by any permitted
attempt, assuming perfect post-hoc selection. This is an oracle upper bound.
Evaluator scores never guide actions, triggers, early stopping or attempt
selection during execution. First-attempt success, actual attempt counts,
component costs and failed/infeasible cells make that upper bound interpretable.
