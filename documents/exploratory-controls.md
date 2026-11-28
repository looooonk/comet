# Exploratory controls

Three opt-in controls, one accounting option and one schedule option test
what a full-history rebuild restores. They are **outside the main experiment
matrix**: one contributor authorized the controls on November 14, 2026, the
accounting option on November 15 and the schedule option on November 16, the
team has not reviewed them, and their results stay separate from the Q1 and
Q2 comparisons in the [research contract](research-direction.md). They add no
eviction method. The pinned selectors, budget and one-rebuild limit are
unchanged. Retention accounting changes only for a condition that sets
`prompt_outside_budget`, and only while a turn is being read for a condition
that sets `eviction_schedule`. A configuration that does not name a control
behaves and serializes exactly as before.

| Control | Configuration | What it does |
| --- | --- | --- |
| Protected system prompt | `"protect_prompt": true` on a condition | The system turn's KV entries, through its end marker, are never evicted |
| Text reminder | `"reminder": true` on a condition | The system prompt is sent again as text, once, where the fixed policy would rebuild |
| Symptom-triggered rebuild | `"recovery": "symptom"` with `triggers.symptom_markers` | The one allowed rebuild fires when a tool observation first contains a marker |
| System prompt outside the budget | `"prompt_outside_budget": true` on a condition | The retention fraction applies to the tokens after the system turn, and the system turn's entries are added to the target |
| Eviction schedule | `"eviction_schedule": "first_turn"` or `"turn"` on a condition | Appended text is compacted once after it has been read whole, instead of after every prefill chunk |

## Protected system prompt

Each pinned selector already keeps a fixed number of leading entries, its sink.
Protection raises that existing parameter to the length of the system turn and
changes nothing else in the selector. Protected entries count **inside** the
retention target, so a protected condition stores the same number of KV entries
as its unprotected twin once the transcript is long enough:

$$\text{target} = \min\left(n, \max\left(\lceil r n \rceil, p + m\right)\right)$$

for $n$ logical tokens, retention $r$, $p$ protected tokens and the method's
ordinary mandatory floor $m$. While $\lceil r n \rceil < p + m$ the cache holds
more than the configured fraction; report $p$ and the first token count at
which the two targets agree. Full-cache conditions cannot be protected. The
Mini-SGLang engine does not implement protection and rejects it.

## System prompt outside the budget

Counting a protected prompt inside the target has a side effect at short
contexts. The engine compacts after every prefill chunk, so while
$\lceil r n \rceil < p + m$ the cache holds the prompt and only $m$ further
entries. With the 673-token prompt at 50% retention that lasts until 1,393
tokens. What is evicted there is the start of the first user turn, which
states the task, and it does not return without a rebuild.

`prompt_outside_budget` takes the system turn out of the denominator:

$$\text{target} = \min\left(n, p + \max\left(\lceil r (n - p) \rceil, m\right)\right)$$

for $n > p$, and nothing is evicted while $n \le p$. The tokens after the
prompt keep the configured fraction at every length. The option is independent
of protection. With `protect_prompt` the prompt's entries are pinned. Without
it the selector may keep the same number of entries anywhere, which gives a
control with an equal entry count and nothing pinned.

**This departs from the contract's retention definition.** A condition with
the option stores $p(1 - r)$ more entries per layer and head than its nominal
retention: about 337 for the 673-token prompt at 50%, which is 60% of a
3,355-token transcript and 54% of an 8,000-token one. Report the entries
actually held, never describe such an arm as 50% without that qualifier, and
compare it with the unpinned arm of equal entry count before attributing a
difference to pinning.

## Eviction schedule

The hybrid engine compacts after every prefill chunk of 128 tokens and after
every generated token. The pinned Mini-SGLang engine never evicts between
prefill chunks; see the
[backend note](hybrid-backend.md#state-and-compaction-contract). During
prefill the hybrid selector therefore chooses what to keep
from a turn it has only partly read, and what it evicts does not return
without a rebuild. `eviction_schedule` changes when the selector runs during
prefill and nothing else:

| Value | Prefill of an appended block | Decoding |
| --- | --- | --- |
| `chunk` (default) | Compacted after every chunk | Compacted after every token |
| `first_turn` | The attempt's first block is compacted once, after all of it; later blocks as `chunk` | Unchanged |
| `turn` | Every block is compacted once, after all of it | Unchanged |

A block is the text one generation call appends: the first transcript, or a
tool response with the next assistant header. The selector, its parameters
and the retention target are those of the default schedule, so the cache
holds exactly its target when each token is generated. A rebuild is
unaffected: it already prefills the whole transcript and compacts once.

`first_turn` with no rebuild leaves the cache in the state that a rebuild at
the first trigger check produces, which is how the
[earlier study](records/qwen9b/a6000-dev19-prefill.md) of one compaction
after the first turn ran. The difference is that the attempt's one allowed
rebuild is not spent.

**This departs from the contract's retention definition while a block is
read.** Until its one compaction, a deferred block is cached whole on top of
the entries already held, so the cache exceeds its target by up to the
block's length. The excess is transient and counts toward peak KV memory and
the VRAM cap like any other allocation. A block that would exceed the cap
fails the attempt as an out-of-memory failure; it is not refused ahead of
time as a rebuild is. Report peak KV memory and the largest
deferred block beside every scheduled arm, and never describe a peak-memory
saving for such an arm from its retention alone.

Each compaction that closes a deferred block is recorded in the trajectory's
retention events with `deferred_tokens`, the block's length. An attempt of a
scheduled condition records its `eviction_schedule`. Deferred compaction time
is charged as prefill and reported as compaction time, as chunk compaction
is.

## Text reminder

The reminder is the text-only counterpart of the fixed rebuild. After the tool
call that reaches `triggers.fixed_tool_calls`, the runner appends the unchanged
system prompt in a `<system_reminder>` block to the user turn that carries the
tool response. It is sent once per attempt, repairs no KV entry and consumes
no rebuild allowance. Its tokens are ordinary transcript tokens: they count
toward context length, are charged as prefill, and are evicted like any other
text. The repeat is verbatim, not a list of the rules an agent was seen to
break, so that it uses no more knowledge of the failure than a rebuild does.

## Symptom-triggered rebuild

`symptom_markers` is a list of exact substrings. An observation that contains
one, whether a tool response or the runner's own invalid-action message, counts
as a symptom. The `symptom` policy rebuilds before the next generation after
the first symptom, subject to the same admission checks and the one-rebuild
limit. An attempt with no symptom never rebuilds. Markers are ordinary
execution observations; evaluator output never reaches the policy. Text the
runner appends as execution feedback is not searched. Markers chosen from
observed failures are tuned settings: choose them on train/dev and report
which tasks informed them.

## Measurement

`"retention_diagnostic": true` on an experiment makes every turn also record
`system_prompt_retained`, the share of the system turn's entries still cached
when the action was generated, averaged over attention layers and KV heads,
and `reminder_retained` for the reminder block after it is sent. When the
environment names its task statement, every turn also records
`task_statement_retained` for that span and the trajectory records the span as
`statement_span`. The AppWorld adapter names the instruction as the first user
turn renders it. Reminder and statement offsets are exact to within one token
at each end. The measurement runs on the shared wall-clock budget and its time
is recorded as `retention_diagnostic`. It adds no budget check, so it cannot
change where an attempt ends. Without the field nothing is measured or
recorded. A statement lookup that fails is recorded as `statement_span_error`
and does not end the attempt. The statement measurement was added on November
15, 2026, so earlier runs with the field do not carry it. Do not resume such a
run on later source: its attempts would then differ in recorded fields and in
measurement time.

## Limits

- Protection, the budget option, the schedule option and the measurement need
  the hybrid backend; other backends are rejected when the configuration
  loads.
- None of the controls is defined for the checkpoint diagnostic. A restored
  branch inherits its tool and symptom counts from the full-cache source, so
  the configuration is rejected. A branch also starts from a cache that was
  never read under the schedule.
- A full-cache condition evicts nothing and cannot name a schedule.
- The shared figure code groups conditions by method, retention and recovery
  policy and does not plot control arms.

## Not authorized

No test-split run of these controls or of the recovery arms is authorized.
Their settings are not frozen, and held-out tasks are a shared resource the
team has not agreed to spend on them.
