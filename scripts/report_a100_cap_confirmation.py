"""Declared analysis of the dev confirmation of the memory-cap search's kept policy, K1 and K2.

Design: documents/records/qwen9b/a100-cap-confirmation-design.md. Committed before any outcome of
the confirmation existed. Reads scored slim exports only. Every difference is paired by task at
seed 17 within the A100 80GB cohort.
"""

import argparse
import json
from pathlib import Path

from report_schedule_study import summary

from comet.config import Experiment
from comet.declared import adjudicate, arm_cells, compare, contrast, load_exports, task_means

DRAWS, SEED = 10000, 20261208
CONFIGS = Path(__file__).resolve().parents[1] / "configs" / "qwen9b" / "a6000"
# Recovery policy the search kept; the baseline never rebuilds.
KEPT = "symptom"
RUNS = {1024: "a100-cap-11-confirm-b1024-s17", 2048: "a100-cap-12-confirm-b2048-s17"}
ARMS = {
    f"{policy}_{budget}": [(run, f"agentkv_b{budget}_turn_{recovery}")]
    for budget, run in RUNS.items()
    for policy, recovery in (("kept", KEPT), ("baseline", "never"))
}
# Identifier, left arm, right arm, expected sign (0 when none was declared).
DECLARED = [("K1", "kept_1024", "baseline_1024", +1), ("K2", "kept_2048", "baseline_2048", 0)]


def contrasts(exports, tasks, field):
    """The declared comparisons on one field and one set of tasks, without adjustment or verdict."""
    return [
        {
            "id": name,
            "expected_sign": sign,
            **contrast(exports, ARMS, left, right, field, tasks, draws=DRAWS, seed=SEED),
        }
        for name, left, right, sign in DECLARED
    ]


def declared(exports, tasks, field):
    rows = contrasts(exports, tasks, field)
    ran = [row for row in rows if "difference" in row]
    # Holm counts both declared comparisons, including one the credit did not reach.
    missing = {"task_ci95": [0, 0], "family_ci95": [0, 0], "family_p": 1.0, "expected_sign": 0}
    judged = iter(adjudicate(ran + [missing] * (len(rows) - len(ran))))
    return [next(judged) if "difference" in row else row for row in rows]


def budget_interaction(exports, tasks):
    """Gain of the kept policy at 1,024 entries minus its gain at 2,048: larger at the tighter cap if > 0."""
    means = {}
    for arm, sources in ARMS.items():
        cells = arm_cells(exports, sources, tasks)
        if not cells:
            return {"unavailable": arm}
        means[arm] = task_means({(c["task_id"], c["seed"]): c["oracle_success"] for c in cells})
    tight = {t: means["kept_1024"][t] - means["baseline_1024"][t] for t in tasks}
    loose = {t: means["kept_2048"][t] - means["baseline_2048"][t] for t in tasks}
    return compare(tight, loose, draws=DRAWS, seed=SEED)


def scopes():
    dev19 = list(Experiment.load(CONFIGS / "dev19-schedule-v1.json").task_ids)
    dev38 = list(Experiment.load(CONFIGS / "dev38-schedule-v1.json").task_ids)
    return {"dev57": dev19 + dev38, "dev19": dev19, "dev38": dev38}


def build_record(exports, scopes):
    """Only `declared_oracle`, on the 57 tasks, carries the adjustment and the support verdict."""
    return {
        "design": "documents/records/qwen9b/a100-cap-confirmation-design.md",
        "bootstrap": {"draws": DRAWS, "seed": SEED},
        "exports": sorted(exports),
        "declared_oracle": declared(exports, scopes["dev57"], "oracle_success"),
        "descriptive": {
            scope: {
                "declared_comparisons_oracle_unadjusted": contrasts(
                    exports, tasks, "oracle_success"
                ),
                "declared_comparisons_first_attempt_unadjusted": contrasts(
                    exports, tasks, "single_attempt_success"
                ),
                "gain_at_1024_minus_gain_at_2048": budget_interaction(exports, tasks),
                "arms": {
                    arm: summary(cells)
                    if (cells := arm_cells(exports, sources, tasks))
                    else {"unavailable": True}
                    for arm, sources in ARMS.items()
                },
            }
            for scope, tasks in scopes.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("exports", type=Path, nargs="+")
    args = parser.parse_args()
    record = build_record(load_exports(args.exports), scopes())
    args.output.write_text(json.dumps(record, indent=1) + "\n")
    shown = (
        "difference",
        "left",
        "right",
        "task_ci95",
        "family_ci95",
        "holm_p",
        "supported_after_holm",
        "unavailable",
    )
    for row in record["declared_oracle"]:
        print(
            row["id"],
            row["left_arm"],
            "minus",
            row["right_arm"],
            {key: row[key] for key in shown if key in row},
        )


if __name__ == "__main__":
    main()
