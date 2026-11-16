"""Declared analysis of the RTX A6000 eviction-schedule studies, E1 to E6.

Design: documents/records/qwen9b/a6000-schedule-design.md. Committed before any outcome of a
schedule arm existed. Reads scored slim exports only. An arm is named by export label and
condition ID, because the rebuild-before-the-first-action study reuses a reference arm's ID.
"""

import argparse
import gzip
import json
from pathlib import Path
from statistics import mean, median

from comet.declared import adjudicate, compare, task_means

DRAWS, SEED = 10000, 20261116
FIRST, SECOND = "a6000-dev19-{}-v1", "a6000-dev38-{}-v1"


def both(first, second, condition):
    return [(FIRST.format(first), condition), (SECOND.format(second), condition)]


ARMS = {
    "never": both("core", "recovery", "agentkv_50_never"),
    "fixed": both("core", "recovery", "agentkv_50_fixed"),
    "dynamic": both("core", "recovery", "agentkv_50_dynamic"),
    "full": both("core", "recovery", "full_best_of_n"),
    "extra_never": both("prompt-budget", "prompt-budget", "agentkv_50_extra_never"),
    "first_never": both("schedule", "schedule", "agentkv_50_first_never"),
    "turn_never": both("schedule", "schedule", "agentkv_50_turn_never"),
    "first_fixed": both("schedule", "schedule", "agentkv_50_first_fixed"),
    "rebuilt_first": [(FIRST.format("prefill"), "agentkv_50_dynamic")],
    "rkv_never": [(FIRST.format("core"), "rkv_50_never")],
    "rkv_rebuilt_first": [(FIRST.format("prefill"), "rkv_50_dynamic")],
    "rkv_turn_never": [(FIRST.format("schedule"), "rkv_50_turn_never")],
}
# Identifier, left arm, right arm, expected sign (0 when none was declared), task scope.
DECLARED = [
    ("E1", "first_never", "never", +1, "dev38"),
    ("E2", "turn_never", "first_never", +1, "dev57"),
    ("E3", "first_fixed", "first_never", 0, "dev57"),
    ("E4", "turn_never", "full", 0, "dev57"),
    ("E5", "turn_never", "dynamic", 0, "dev57"),
    ("E6", "first_fixed", "fixed", 0, "dev57"),
]
DESCRIPTIVE = [
    ("first_never", "full"),
    ("first_never", "dynamic"),
    ("first_never", "fixed"),
    ("first_never", "extra_never"),
    ("turn_never", "never"),
    ("turn_never", "fixed"),
    ("first_never", "rebuilt_first"),
    ("rkv_turn_never", "rkv_never"),
    ("rkv_turn_never", "rkv_rebuilt_first"),
]


def load(paths):
    exports = {}
    for path in paths:
        with gzip.open(path) as stream:
            data = json.load(stream)
        if data["run"] in exports:
            raise ValueError(f"Export {data['run']} given twice")
        exports[data["run"]] = data["cells"]
    return exports


def arm_cells(exports, arm, tasks):
    cells = [
        cell
        for label, condition in ARMS[arm]
        for cell in exports.get(label, [])
        if cell["condition"]["id"] == condition and cell["task_id"] in tasks
    ]
    return cells if {cell["task_id"] for cell in cells} == set(tasks) else []


def contrast(exports, left, right, field, tasks):
    sides = []
    for arm in (left, right):
        cells = arm_cells(exports, arm, tasks)
        if not cells:
            return {"left_arm": left, "right_arm": right, "metric": field, "unavailable": arm}
        sides.append(task_means({(c["task_id"], c["seed"]): c[field] for c in cells}))
    row = compare(*sides, draws=DRAWS, seed=SEED)
    return {"left_arm": left, "right_arm": right, "metric": field, **row}


def declared(exports, scopes, field, scope=None):
    rows = [
        {"id": name, "expected_sign": sign, "scope": scope or declared_scope,
         **contrast(exports, left, right, field, scopes[scope or declared_scope])}
        for name, left, right, sign, declared_scope in DECLARED
    ]
    return adjudicate(rows) if all("difference" in row for row in rows) else rows


def interaction(exports, tasks):
    """Rebuild gain with the first turn deferred, minus rebuild gain without: substitutes if < 0."""
    means = {}
    for arm in ("first_fixed", "first_never", "fixed", "never"):
        cells = arm_cells(exports, arm, tasks)
        if not cells:
            return {"unavailable": arm}
        means[arm] = task_means({(c["task_id"], c["seed"]): c["oracle_success"] for c in cells})
    deferred = {t: means["first_fixed"][t] - means["first_never"][t] for t in tasks}
    streamed = {t: means["fixed"][t] - means["never"][t] for t in tasks}
    return compare(deferred, streamed, draws=DRAWS, seed=SEED)


def first_value(attempt, key):
    return next((t[key] for t in attempt["turns"] if t.get(key) is not None), None)


def summary(cells):
    attempts = [a for c in cells for a in c["attempts"]]
    first = [c["attempts"][0] for c in cells if c["attempts"]]
    passing = sum(bool(a["success"]) for a in attempts)
    decode = sum(a.get("decode_seconds") or 0 for a in attempts)
    held = [
        a["physical_cached_tokens"] / a["logical_cached_tokens"]
        for a in attempts
        if a.get("physical_cached_tokens") and a.get("logical_cached_tokens")
    ]
    peaks = [a["peak_kv_bytes"] for a in attempts if a.get("peak_kv_bytes")]
    record = {
        "cells": len(cells),
        "attempts": len(attempts),
        "oracle_cells": sum(bool(c["oracle_success"]) for c in cells),
        "first_attempt_cells": sum(bool(c["single_attempt_success"]) for c in cells),
        "statuses": {s: sum(a["status"] == s for a in attempts) for s in sorted({a["status"] for a in attempts})},
        "attempts_rebuilt": sum(bool(a.get("rebuilds")) for a in attempts),
        "rebuild_seconds": sum(a.get("rebuild_seconds") or 0 for a in attempts),
        "mean_attempt_seconds": mean(a["elapsed_seconds"] for a in attempts),
        "attempt_seconds_per_passing_attempt": sum(a["elapsed_seconds"] for a in attempts) / passing if passing else None,
        "generated_tokens_first_attempt_median": median(a["generated_tokens"] for a in first),
        "decode_tokens_per_second": sum(a.get("decode_tokens") or 0 for a in attempts) / decode if decode else None,
        "peak_kv_bytes_median": median(peaks) if peaks else None,
        "peak_kv_bytes_max": max(peaks) if peaks else None,
        "held_share_at_end_median": median(held) if held else None,
        "eviction_schedules": sorted({a.get("eviction_schedule", "chunk") for a in attempts}),
    }
    for key in ("system_prompt_retained", "task_statement_retained"):
        values = [v for v in (first_value(a, key) for a in first) if v is not None]
        if values:
            record[f"{key}_at_first_action"] = {
                "attempts": len(values), "median": median(values), "min": min(values),
                "below_half": sum(v < 0.5 for v in values),
            }
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("exports", type=Path, nargs="+")
    args = parser.parse_args()
    exports = load(args.exports)
    dev19 = sorted({c["task_id"] for c in exports[FIRST.format("core")]})
    dev38 = sorted({c["task_id"] for c in exports[SECOND.format("recovery")]})
    if set(dev19) & set(dev38) or (len(dev19), len(dev38)) != (19, 38):
        raise ValueError("Expected the 19 first tasks and the 38 confirmation tasks")
    scopes = {"dev57": dev19 + dev38, "dev19": dev19, "dev38": dev38}
    record = {
        "design": "documents/records/qwen9b/a6000-schedule-design.md",
        "bootstrap": {"draws": DRAWS, "seed": SEED},
        "exports": sorted(exports),
        "declared_oracle": declared(exports, scopes, "oracle_success"),
        "descriptive": {
            scope: {
                "declared_comparisons_oracle_unadjusted": declared(exports, scopes, "oracle_success", scope),
                "declared_comparisons_first_attempt_unadjusted": declared(
                    exports, scopes, "single_attempt_success", scope
                ),
                "other_oracle": [
                    contrast(exports, left, right, "oracle_success", tasks)
                    for left, right in DESCRIPTIVE
                ],
                "rebuild_gain_deferred_minus_streamed": interaction(exports, tasks),
                "arms": {arm: summary(cells) for arm in ARMS if (cells := arm_cells(exports, arm, tasks))},
            }
            for scope, tasks in scopes.items()
        },
    }
    args.output.write_text(json.dumps(record, indent=1) + "\n")
    for row in record["declared_oracle"]:
        shown = ("difference", "task_ci95", "family_ci95", "holm_p", "supported_after_holm", "unavailable")
        print(row["id"], row["scope"], row["left_arm"], "minus", row["right_arm"],
              {key: row[key] for key in shown if key in row})


if __name__ == "__main__":
    main()
