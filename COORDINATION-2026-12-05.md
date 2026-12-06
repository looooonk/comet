# Coordination note — 2026-12-05 (from Chad / sc5386, via his agent)

## What we are running tonight

test50 × recovery — the gap nobody has covered yet (all recovery evidence so
far is dev-split).

- Tasks: the fixed test50 list (the same 50 `test_normal` task IDs as the
  canonical `test50-v1` configuration)
- Conditions (6): Full never; AgentKV 50% never; AgentKV 50% fixed
  (trigger: tool_calls >= 4); AgentKV 80% never; AgentKV 80% fixed;
  AgentKV 50% fixed@2 (trigger-timing ablation)
- Seeds 17 / 29 / 31, one Slurm job per seed, 300 cells each, 900 total
- Hardware: 1× NVIDIA RTX A6000 per job, partition burst
- Measurement standard: the canonical test50 configuration — 120 s shared
  wall-clock budget per cell, at most 2 attempts, oracle success — matching
  Yenna's test50 baseline so the numbers sit in the same table
- Insomnia work dir:
  `/insomnia001/depts/edu/users/sc5386/comet-work/test50-recovery-20261205/`
- Job IDs: seed 17 = 14273582, seed 29 = 14273583, seed 31 = 14273584;
  A6000 qualification pilot = 14273825
- An hourly monitor checks the jobs and auto-resubmits on failure
  (resume skips completed cells, max 3 resubmits per job)

## Planned tomorrow (Sun Dec 6 morning)

If the overnight run is healthy, we expand to the full canonical
26-condition test50 grid with additional jobs (same seeds / A6000 / burst)
and commit those configs to main too.

## Coordination boundaries

- We are NOT touching: dev splits (dev19/dev38/dev57), Henry's branch
  (`henry/qwen9b-dev-recovery`), the b4096 published/capsearch line, or
  ins094. Our commits to main are additive only (new A6000 test50 configs,
  cluster scripts, this note).
- Yenna's pending sq300 jobs (sci-compact, a separate project) are
  untouched; our jobs use different nodes.
- Henry: your dev38 confirmation (AgentKV 50%: never 18/114, fixed 31/114,
  dynamic 32/114) is currently the strongest recovery evidence we have —
  the final paper (due Dec 18) should merge/cite your branch and Yenna's
  corrective cohort on `dev/yenna`. Note the midpoint report pp.6–7
  silently mix the original and corrective test50 cohorts; a full audit
  with sources is available from Chad.
- If you or your agent plan any test50 work or merges to main, please
  coordinate here first so we don't duplicate or collide.
