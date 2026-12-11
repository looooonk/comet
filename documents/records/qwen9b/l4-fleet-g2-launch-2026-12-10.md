# L4 fleet group 2 launch, December 10, 2026

The first held-out unit started at 7:17 p.m. ET on December 10. Google Batch
job `gpu-20261210-235503-2cda02` uses one on-demand `g2-standard-8` in
`us-central1-c`. The previous queued job ended before allocating a VM. Its
verified input archive supplied the new job. The bundled experiment source
is `acf6ce4`; the runner, hybrid dependency lock and group 2 settings match
the copies on this branch.

The GPU passed all 23 in-process qualification checks and the separate
process-interruption and resume test. The two-task train pilot
`comet-run:5adfece5-1729-4cb4-afcc-599969a79b9f` supplied the freeze
evidence for all nine units. The resolved configurations under
[`configs/qwen9b/l4`](../../../configs/qwen9b/l4/) were retrieved from the
worker's verified freeze archive.

Each unit runs StreamingLLM at 25% and R-KV at 90% and 75% on the same 50
`test_normal` tasks. The three recovery policies (never, fixed and dynamic)
each run seeds 17, 29 and 31. Each cell has 120 seconds across up to two
sequential attempts and a 21 GiB peak total-VRAM cap. The launcher backs up
closed cells to Cloud Storage and archives each unit after offline scoring
and analysis. This record covers the launch and its qualification.
