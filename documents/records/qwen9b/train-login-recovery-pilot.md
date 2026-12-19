# Can a rejected login trigger useful KV recovery?

This exploratory train study compares one recovery after the first AppWorld
login rejection with never rebuilding and rebuilding after four tool calls.
All arms retain 50% of eligible attention KV with AgentKV. The new policy reads
only the tool observation available to the agent. The ordinary error feedback
and four-consecutive-error limit apply in all arms.

## Timing evidence used to authorize the pilot

The Blackwell train fine-grid run (`qwen9b-train-finegrid-blackwell-v2`)
contains three seed-17 AgentKV 50% never-rebuild cells. In the first attempt:

| Task | First rejected turn | Later recorded turns | Lower bound on shared seconds left |
| --- | ---: | ---: | ---: |
| 34d9492_1 | 4 | 12 | 45.95 |
| 76f2c72_1 | 6 | 18 | 28.66 |
| 771d8fc_1 | None | n/a | n/a |

Each lower bound is the 120-second cell budget minus the cumulative elapsed
time at the end of attempt zero, rounded down. The observations lack per-turn
timestamps. Task 76f2c72_1 also had a rejection on turn five of its second
attempt and four later turns. Its final cell time supplies no positive lower
bound for this later event.

On the A6000 dev19 core run, the 15 admitted AgentKV 50% fixed rebuilds in
first attempts at seed 17 took a median 3.24 seconds (2.26 to 8.92).
Across those attempts the median of total inference seconds divided by the
number of generation decisions was 4.06 seconds. These measurements justify
a feasibility pilot. Timing and success outcomes are analyzed within device.

## Predeclared comparison

The train manifest was ranked by the hexadecimal SHA-256 of the UTF-8 string
`comet-login-pilot-v1/<task_id>`. Take the first variant of each distinct
family and stop at 24 families. The committed config lists all IDs. Seed 17,
one RTX A6000, Qwen3.5-9B, 24 GiB total cap, 16K context, and at most two
sequential attempts share 120 seconds per task and condition.

The signal is an execution failure ending in AppWorld's HTTP 401 exception
with message `Invalid credentials`. All arms record the first signal's turn
and remaining cell seconds. In the login-error arm the next generation
decision requests one rebuild. A rejected admission gets no second request.
A terminal error streak, context limit or exhausted budget can prevent the
agent from reaching that next decision.

The primary outcome is first-attempt task success across all 24 tasks per
arm. Compare paired gains and losses against each control. Secondary outcomes
are oracle success, trigger exposure, completed rebuilds and their time,
remaining time at first rejection, and whether another login was attempted
and succeeded. Inspect subsequent tool observations for positive evidence of
successful authentication; an absence of further errors alone is inconclusive.
Interpret low trigger exposure as a limit on the pilot's power.

## Execution

The Slurm launcher takes the source repository, full commit and a fresh
absolute output directory. Supply the pinned hybrid runtime source and archive,
AgentKV selector directory, AppWorld data and model snapshot through the
environment variables at the top of the launcher. Put Python 3.12 and uv on
PATH. The launcher stages a private environment and AppWorld state, runs the
three conditions, then scores and analyzes the completed cells offline.
