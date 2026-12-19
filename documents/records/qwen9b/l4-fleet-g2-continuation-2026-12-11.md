# Group 2 L4 continuation, December 11, 2026

The December 10 job stopped advancing in its fourth unit. The three
never-recovery units had finished offline scoring and 112 of 150 cells had
closed in fixed recovery, seed 17. All 562 closed test cells were preserved.

In the next cell, `c77c005_2-rkv_75_fixed-17`, the first attempt's ninth
AppWorld tool call repeatedly queried the simulated Venmo profile API with
a missing email. The generated loop caught every exception. The runner's
in-process deadline also raises an exception. Live stack inspection located
the loop inside the tool call. Fixed recovery had already completed in 7.0 s.

Before stopping the worker, the campaign directories, original scored
archives, frozen configurations, attempt journals and AppWorld output
directories were archived. Both archives were verified locally and read back
from Cloud Storage. The in-flight journal retains eight completed tool calls
and one rebuild. Its ordinary resume outcome is an interruption at the full
120-second cell budget. The attempt is retained in the denominator.

The continuation runs in `northamerica-northeast2-b` and uses one
on-demand NVIDIA L4 on the same `g2-standard-8`
machine shape, with the original 21 GiB cap. A separate process supervises
the unmodified scientific runner. After an overrun it stops the worker,
records the affected cell and invokes normal resume. Model loading still
occurs outside the task budget. Each unit is evaluated offline after execution.

| Artifact | ID |
| --- | --- |
| Original Batch job | `gpu-20261210-235503-2cda02` |
| Continuation Batch job | `gpu-20261212-014237-6e640a` |
| Original staged research checkout | `8d5618d6a03002ad65eaa0f2d9f8a6b65e83ff22` |
| Campaign archive SHA-256 | `7d5d206f810e9f2b3f64c4e3a218cdc4cd5627eeba30e32d7bdff4919ceb3811` |

The CPU suite passed 384 tests. In a separate three-cell CPU fixture with the
real journal writer, the supervisor stopped a sleeping trajectory, the runner
retired it with exactly one interrupted attempt, and the following cell
completed. Restoring a copy of the actual stalled journal also retained its
single attempt and charged 120 seconds.

All 7,516 files in the 562 previously closed cells matched byte for byte
when read back from the continuation worker's Cloud Storage backups.

The replacement L4 passed all 23 in-process qualification checks and the
separate process-interruption/resume check. The held-out run resumed at
8:59 p.m. ET. It skipped the three scored units, archived the original
stalled cell with one interrupted attempt and 120 seconds charged, then
opened the next scheduled cell, `ffe6d5e_1-rkv_75_fixed-17`.
That cell closed and was backed up at 9:01:51 p.m. ET. Its first attempt
completed and its second timed out. At 9:02 p.m., 564 of 1,350 test cells
had terminal journals and the next task had an in-flight cloud backup.
