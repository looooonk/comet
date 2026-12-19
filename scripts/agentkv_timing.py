"""Prepare and summarize the paired AgentKV 50% dev timing experiment."""

import argparse
import csv
import json
from dataclasses import replace
from pathlib import Path

from comet.config import Experiment

BASE = Path(__file__).resolve().parents[1] / "configs/qwen9b/blackwell/dev19-recovery-v1.json"
ARMS = ("fixed-3", "fixed-2", "fixed-4", "never", "fixed-1", "dynamic")
BLOCKS = 3


def plan(block):
    base = Experiment.load(BASE)
    tasks = base.task_ids[block::BLOCKS]
    for arm in ARMS[block:] + ARMS[:block]:
        policy = arm.split("-")[0]
        calls = int(arm[-1]) if policy == "fixed" else 4
        condition = next(c for c in base.conditions if c.id == f"agentkv_50_{policy}")
        config = replace(
            base,
            experiment_id=f"qwen9b-dev19-agentkv-timing-a6000-v1-{block}-{arm}",
            task_ids=tasks,
            conditions=[condition],
            triggers=replace(base.triggers, fixed_tool_calls=calls),
            engine=replace(base.engine, device_name="NVIDIA RTX A6000"),
            notes="Paired dev19 AgentKV timing pilot. Six policies share one GPU per task block.",
        )
        config.validate()
        yield arm, config


def prepare(directory, block):
    directory.mkdir(parents=True, exist_ok=True)
    for arm, config in plan(block):
        path = directory / f"{arm}.json"
        if not path.exists():
            with path.open("x") as stream:
                json.dump(config.to_dict(), stream, indent=2)
        if Experiment.load(path).digest != config.digest:
            raise ValueError(f"Configuration mismatch at {path}")
        print(arm)


def summarize(root):
    rows = {arm: {} for arm in ARMS}
    for block in range(BLOCKS):
        for arm, config in plan(block):
            path = root / f"block-{block}" / arm / "scores.json"
            data = json.loads(path.read_bytes())
            if data["status"] != "completed" or data["config_digest"] != config.digest:
                raise ValueError(f"Incomplete or incompatible scores at {path}")
            cells = data["cells"]
            if sorted(c["task_id"] for c in cells) != sorted(config.task_ids):
                raise ValueError(f"Task mismatch at {path}")
            for cell in cells:
                if not cell["completed"] or cell["seed"] != 17:
                    raise ValueError(f"Invalid cell at {path}")
                rows[arm][cell["task_id"]] = cell
    with (root / "timing.csv").open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "policy",
                "tasks",
                "first_successes",
                "oracle_successes",
                "gains_vs_never",
                "losses_vs_never",
                "interrupted_attempts",
            ]
        )
        for arm, tasks in rows.items():
            outcomes = [c["oracle_success"] for c in tasks.values()]
            differences = [
                c["oracle_success"] - rows["never"][task]["oracle_success"]
                for task, c in tasks.items()
            ]
            writer.writerow(
                [
                    arm,
                    len(tasks),
                    sum(c["single_attempt_success"] for c in tasks.values()),
                    sum(outcomes),
                    differences.count(1),
                    differences.count(-1),
                    sum(
                        a["status"] == "interrupted" for c in tasks.values() for a in c["attempts"]
                    ),
                ]
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--prepare-block", type=int, choices=range(BLOCKS))
    args = parser.parse_args()
    if args.prepare_block is None:
        summarize(args.root)
    else:
        prepare(args.root / f"block-{args.prepare_block}" / "configs", args.prepare_block)
