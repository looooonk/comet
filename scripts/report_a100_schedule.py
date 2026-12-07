"""Declared analysis of the eviction-schedule replication on the A100 80GB cohort, R1 to R5.

Design: documents/records/qwen9b/a100-schedule-design.md. Committed before any outcome of the
replication existed. Reads scored slim exports only. A comparison uses the seeds both of its
arms completed, so every difference is paired by task and seed.
"""

import argparse
import json
from pathlib import Path

from report_schedule_study import summary

from comet.config import Experiment
from comet.declared import adjudicate, arm_cells, compare, load_exports, task_means

DRAWS, SEED = 10000, 20261207
CONFIGS = Path(__file__).resolve().parents[1] / "configs" / "qwen9b" / "a6000"
# Pair and reference runs by seed, in the declared order of execution.
RUNS = {
    17: ("a100-sched-1-pair-s17", "a100-sched-2-refs-s17"),
    29: ("a100-sched-3-pair-s29", "a100-sched-5-refs-s29"),
    31: ("a100-sched-4-pair-s31", "a100-sched-6-refs-s31"),
}
CONDITIONS = {
    "never": (0, "agentkv_50_never"),
    "first_never": (0, "agentkv_50_first_never"),
    "full": (1, "full_best_of_n"),
    "fixed": (1, "agentkv_50_fixed"),
    "first_fixed": (1, "agentkv_50_first_fixed"),
}
ARMS = {
    arm: [(runs[group], condition) for runs in RUNS.values()]
    for arm, (group, condition) in CONDITIONS.items()
}
# Identifier, left arm, right arm, expected sign (0 when none was declared), task scope.
DECLARED = [
    ("R1", "first_never", "never", +1, "dev38"),
    ("R2", "fixed", "never", +1, "dev57"),
    ("R3", "first_fixed", "first_never", 0, "dev57"),
    ("R4", "first_never", "full", 0, "dev57"),
    ("R5", "first_fixed", "fixed", 0, "dev57"),
]
DESCRIPTIVE = [("never", "full"), ("fixed", "full"), ("first_fixed", "full")]


def complete(exports, arm, tasks):
    """Cells of an arm at the seeds where it has every task, by seed."""
    by_seed = {}
    for cell in arm_cells(exports, ARMS[arm], tasks):
        by_seed.setdefault(cell["seed"], []).append(cell)
    return {seed: cells for seed, cells in by_seed.items() if len(cells) == len(tasks)}


def paired(exports, left, right, field, tasks):
    sides = {arm: complete(exports, arm, tasks) for arm in (left, right)}
    seeds = sorted(set(sides[left]) & set(sides[right]))
    row = {"left_arm": left, "right_arm": right, "metric": field}
    if not seeds:
        return {**row, "unavailable": next((arm for arm in sides if not sides[arm]), right)}
    means = [
        task_means(
            {(c["task_id"], c["seed"]): c[field] for seed in seeds for c in sides[arm][seed]}
        )
        for arm in (left, right)
    ]
    return {**row, "seeds": seeds, **compare(*means, draws=DRAWS, seed=SEED)}


def declared(exports, scopes, field, scope=None):
    rows = [
        {
            "id": name,
            "expected_sign": sign,
            "scope": scope or own,
            **paired(exports, left, right, field, scopes[scope or own]),
        }
        for name, left, right, sign, own in DECLARED
    ]
    ran = [row for row in rows if "difference" in row]
    # Holm counts all five declared comparisons, including any the credit did not reach.
    missing = {"task_ci95": [0, 0], "family_ci95": [0, 0], "family_p": 1.0, "expected_sign": 0}
    judged = iter(adjudicate(ran + [missing] * (len(rows) - len(ran))))
    return [next(judged) if "difference" in row else row for row in rows]


def interaction(exports, tasks):
    """Rebuild gain with the first turn deferred, minus rebuild gain without: substitutes if < 0."""
    sides = {
        arm: complete(exports, arm, tasks)
        for arm in ("first_fixed", "first_never", "fixed", "never")
    }
    seeds = sorted(set.intersection(*(set(cells) for cells in sides.values())))
    if not seeds:
        return {"unavailable": next(arm for arm in sides if not sides[arm])}
    means = {
        arm: task_means(
            {
                (c["task_id"], c["seed"]): c["oracle_success"]
                for seed in seeds
                for c in by_seed[seed]
            }
        )
        for arm, by_seed in sides.items()
    }
    deferred = {t: means["first_fixed"][t] - means["first_never"][t] for t in tasks}
    streamed = {t: means["fixed"][t] - means["never"][t] for t in tasks}
    return {"seeds": seeds, **compare(deferred, streamed, draws=DRAWS, seed=SEED)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("exports", type=Path, nargs="+")
    args = parser.parse_args()
    exports = load_exports(args.exports)
    dev19 = list(Experiment.load(CONFIGS / "dev19-schedule-v1.json").task_ids)
    dev38 = list(Experiment.load(CONFIGS / "dev38-schedule-v1.json").task_ids)
    scopes = {"dev57": dev19 + dev38, "dev19": dev19, "dev38": dev38}
    record = {
        "design": "documents/records/qwen9b/a100-schedule-design.md",
        "bootstrap": {"draws": DRAWS, "seed": SEED},
        "exports": sorted(exports),
        "declared_oracle": declared(exports, scopes, "oracle_success"),
        "descriptive": {
            scope: {
                "declared_comparisons_oracle_unadjusted": declared(
                    exports, scopes, "oracle_success", scope
                ),
                "declared_comparisons_first_attempt_unadjusted": declared(
                    exports, scopes, "single_attempt_success", scope
                ),
                "other_oracle": [
                    paired(exports, left, right, "oracle_success", tasks)
                    for left, right in DESCRIPTIVE
                ],
                "rebuild_gain_deferred_minus_streamed": interaction(exports, tasks),
                "arms": {
                    arm: {
                        "seeds": sorted(by_seed),
                        **summary([c for cells in by_seed.values() for c in cells]),
                    }
                    for arm in ARMS
                    if (by_seed := complete(exports, arm, tasks))
                },
            }
            for scope, tasks in scopes.items()
        },
    }
    args.output.write_text(json.dumps(record, indent=1) + "\n")
    for row in record["declared_oracle"]:
        shown = (
            "seeds",
            "difference",
            "task_ci95",
            "family_ci95",
            "holm_p",
            "supported_after_holm",
            "unavailable",
        )
        print(
            row["id"],
            row["scope"],
            row["left_arm"],
            "minus",
            row["right_arm"],
            {key: row[key] for key in shown if key in row},
        )


if __name__ == "__main__":
    main()
