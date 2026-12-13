# Exploratory controls

Three opt-in controls, one accounting option and one schedule option test
what a full-history rebuild restores. A reference value of the schedule
option and an entry-budget option reproduce how the AgentKV reference
experiments evict. They are **outside the main experiment matrix**: one
contributor authorized the controls on November 14, 2026, the accounting
option on November 15, the schedule option on November 16 and the reference
schedule and entry budget on November 28, the team has not reviewed them, and
their results stay separate from the Q1 and Q2 comparisons in the
[research contract](research-direction.md). They add no eviction method. The
pinned selectors, time budget and one-rebuild limit are unchanged. Retention
accounting changes only for a condition that sets `prompt_outside_budget`,
only while a turn is being read for a condition that sets a deferred
`eviction_schedule`, and for a condition that sets the reference schedule or
an `entry_budget`, which is not held to a retention fraction. A configuration
that does not name a control behaves and serializes exactly as before.

| Control | Configuration | What it does |
| --- | --- | --- |
| Protected system prompt | `"protect_prompt": true` on a condition | The system turn's KV entries, through its end marker, are never evicted |
| Text reminder | `"reminder": true` on a condition | The system prompt is sent again as text, once, where the fixed policy would rebuild |
| Symptom-triggered rebuild | `"recovery": "symptom"` with `triggers.symptom_markers` | The one allowed rebuild fires when a tool observation first contains a marker |
| System prompt outside the budget | `"prompt_outside_budget": true` on a condition | The retention fraction applies to the tokens after the system turn, and the system turn's entries are added to the target |
| Eviction schedule | `"eviction_schedule": "first_turn"` or `"turn"` on a condition | Appended text is compacted once after it has been read whole, instead of after every prefill chunk |
| Reference eviction schedule | `"eviction_schedule": "reference"` on a condition | Nothing is evicted while text is read or when a turn ends; the selector runs each time a turn reaches a multiple of 128 generated tokens |
| Entry budget | `"entry_budget": B` with `"retention": 1.0` on a condition | The cache keeps at most `B` entries per layer and head, in place of a fraction of the transcript |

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
| `reference` | Never compacted | Compacted when the turn reaches a multiple of 128 generated tokens; see [below](#reference-schedule-and-entry-budget) |

A block is the text one generation call appends: the first transcript, or a
tool response with the next assistant header. The selector, its parameters
and the retention target are those of the default schedule, so the cache
holds exactly its target when each token is generated, except under the
`reference` schedule. A rebuild is unaffected: it already prefills the whole
transcript and compacts once.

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

## Reference schedule and entry budget

Two options reproduce how the AgentKV reference experiments at
`b5280b7c42bd90962712c19f8e0047c89ca40d6d` evict, which no other setting of
this backend does (see the
[backend note](hybrid-backend.md#state-and-compaction-contract)). They are
independent, and either can be set alone.

`"eviction_schedule": "reference"` follows the pinned engine's trigger.
Nothing is evicted while a block is read, directly after it or when a turn
ends. The selector runs each time the number of tokens generated in the
current turn reaches a multiple of 128, the pinned engine's default interval.
The count restarts with every turn. The selection runs once the interval's
last token is sampled, over a cache that does not yet hold it, which is the
pinned engine's order. The interval is not a configuration field. A turn
shorter than 128 generated tokens evicts nothing, so an attempt of short
turns holds the full cache.

`"entry_budget": B` replaces the retention fraction with an absolute count.
The target is $\min(n, B)$ entries per layer and head for $n$ logical
tokens, so nothing is evicted until the cache exceeds $B$. A condition with a
budget sets `"retention": 1.0`, which states that no fraction limits its
cache. The selector and its parameters are unchanged. $B$ must be at least
the method's mandatory floor and below the context limit, where it could
never bind.

**Both depart from the contract's retention definition.** An entry budget is
not a fraction of what full-cache inference stores. Under the reference
schedule the cache also exceeds its target between selections, by a whole
transcript when no turn reaches the interval. Report such an arm by its
budget and by the entries it held: peak KV memory, the share of attempts with
no selection, and the token-averaged share of the full cache attended to
(`comet.eviction_profile.held_share`). Never describe it by a retention
percentage, and never claim a memory saving for a reference-schedule arm from
its budget.

Each selection of the reference schedule is recorded in the retention events
with `turn_generated_tokens`, the turn's count when it ran. The trajectory of
such a condition records every generation call's prefilled and generated
tokens as `generation_calls`, including a call whose turn was cut off. From
those counts `comet.eviction_profile.reference_selections` recomputes the
selections the schedule must have made, which is how a saved attempt is
checked. An attempt records its `entry_budget`. A selection's time is charged
as decoding and reported as compaction time. The reported
`retention_target_tokens` stays $\min(n, B)$ while a reference-schedule cache
holds more.

- A rebuild is not defined under the reference schedule, because the pinned
  engine has none, and such a condition is rejected. A budget under another
  schedule can be rebuilt; the rebuild compacts once to the budget.
- A budget cannot be combined with `protect_prompt` or
  `prompt_outside_budget`.
- "Reference" covers the trigger and the kind of budget. The selectors run in
  this backend with its model, which the pinned engine does not support.
- A budgeted condition states retention 1 and has no place on a retention
  axis. The shared figure code does not plot it.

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

- Protection, the two budget options, the schedule option and the
  measurement need the hybrid backend; other backends are rejected when the
  configuration loads.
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
