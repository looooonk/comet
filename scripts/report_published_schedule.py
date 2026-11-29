"""Declared analysis of the RTX A6000 reference-schedule study, G1 to G6.

Design: documents/records/qwen9b/a6000-published-schedule-design.md. Committed before any
outcome of either new arm existed. Reads scored compact exports only. An arm is named by
export label and condition ID. The entries an attempt held are read from the fields of
`comet.eviction_profile.export_fields`, which the export of the new arms must carry; an
export without them reports those summaries as absent, never as zero.
"""

import argparse
import json
from pathlib import Path
from statistics import mean, median

from comet.declared import adjudicate, arm_cells, contrast, load_exports

DRAWS, SEED = 10000, 20261128
FIRST, SECOND = "a6000-dev19-{}-v1", "a6000-dev38-{}-v1"


def both(first, second, condition):
    return [(FIRST.format(first), condition), (SECOND.format(second), condition)]


ARMS = {
    "full": both("core", "recovery", "full_best_of_n"),
    "never": both("core", "recovery", "agentkv_50_never"),
    "turn_never": both("schedule", "schedule", "agentkv_50_turn_never"),
    "first_never": both("schedule", "schedule", "agentkv_50_first_never"),
    "published": both("published", "published", "agentkv_b4096_reference_never"),
    "budget_turn": both("published", "published", "agentkv_b4096_turn_never"),
}
# Identifier, left arm, right arm, expected sign (0 when none was declared).
DECLARED = [
    ("G1", "published", "full", 0),
    ("G2", "published", "never", +1),
    ("G3", "published", "turn_never", 0),
    ("G4", "budget_turn", "turn_never", 0),
    ("G5", "budget_turn", "full", 0),
    ("G6", "budget_turn", "published", 0),
]
DESCRIPTIVE = [("published", "first_never"), ("budget_turn", "never"), ("budget_turn", "first_never")]


def declared(exports, tasks, field, scope):
    rows = [
        {"id": name, "expected_sign": sign, "scope": scope,
         **contrast(exports, ARMS, left, right, field, tasks, draws=DRAWS, seed=SEED)}
        for name, left, right, sign in DECLARED
    ]
    return adjudicate(rows) if all("difference" in row for row in rows) else rows


def spread(values):
    values = [value for value in values if value is not None]
    if not values:
        return None
    return {"attempts": len(values), "mean": mean(values), "median": median(values),
            "min": min(values), "max": max(values)}


def retained(attempts, key, turn):
    """A measured share at the first or the last turn that recorded one."""
    values = []
    for attempt in attempts:
        recorded = [t[key] for t in attempt["turns"] if t.get(key) is not None]
        if recorded:
            values.append(recorded[turn])
    return spread(values)


def summary(cells):
    attempts = [a for c in cells for a in c["attempts"]]
    first = [c["attempts"][0] for c in cells if c["attempts"]]
    passing = sum(bool(a["success"]) for a in attempts)
    decode = sum(a.get("decode_seconds") or 0 for a in attempts)
    counted = [a["compactions"] for a in attempts if a.get("compactions") is not None]
    profiles = [a["reference_profile"] for a in attempts if a.get("reference_profile")]
    calls = sum(p["calls"] for p in profiles)
    record = {
        "cells": len(cells),
        "attempts": len(attempts),
        "oracle_cells": sum(bool(c["oracle_success"]) for c in cells),
        "first_attempt_cells": sum(bool(c["single_attempt_success"]) for c in cells),
        "statuses": {s: sum(a["status"] == s for a in attempts) for s in sorted({a["status"] for a in attempts})},
        "mean_attempt_seconds": mean(a["elapsed_seconds"] for a in attempts),
        "attempt_seconds_per_passing_attempt": sum(a["elapsed_seconds"] for a in attempts) / passing if passing else None,
        "generated_tokens_first_attempt_median": median(a["generated_tokens"] for a in first),
        "decode_tokens_per_second": sum(a.get("decode_tokens") or 0 for a in attempts) / decode if decode else None,
        "compaction_seconds": spread(a.get("compaction_seconds") for a in attempts),
        "eviction_schedules": sorted({a.get("eviction_schedule", "chunk") for a in attempts}),
        "entry_budgets": sorted({a["entry_budget"] for a in attempts if a.get("entry_budget")}),
        # Entries held: never report these arms by a retention percentage.
        "peak_kv_bytes": spread(a.get("peak_kv_bytes") for a in attempts),
        "held_share_at_end": spread(
            a["physical_cached_tokens"] / a["logical_cached_tokens"]
            for a in attempts
            if a.get("physical_cached_tokens") and a.get("logical_cached_tokens")
        ),
        "held_share_token_average": spread(a.get("held_share") for a in attempts),
        "compactions": spread(counted),
        "attempts_without_eviction": sum(count == 0 for count in counted) if counted else None,
        "first_attempts_without_eviction": sum(a.get("compactions") == 0 for a in first) if counted else None,
    }
    if profiles:
        fired = [p["first_selection_call"] for p in profiles if p["first_selection_call"]]
        record["reference_trigger"] = {
            "attempts": len(profiles),
            "calls": calls,
            "calls_reaching_interval": sum(p["calls_reaching_interval"] for p in profiles),
            "attempts_with_a_firing": sum(p["firings"] > 0 for p in profiles),
            "attempts_with_a_selection": len(fired),
            "first_selection_call": spread(fired),
        }
    for key in ("system_prompt_retained", "task_statement_retained"):
        for name, turn in (("first_action", 0), ("end", -1)):
            if (values := retained(first, key, turn)) is not None:
                record[f"{key}_at_{name}"] = values
    return record


def full_cache_twins(exports, tasks):
    """First attempts of the published arm that evicted nothing, against full cache at that cell."""
    reference = {
        (c["task_id"], c["seed"]): c["attempts"][0]
        for c in arm_cells(exports, ARMS["full"], tasks)
        if c["attempts"]
    }
    first = [c["attempts"][0] for c in arm_cells(exports, ARMS["published"], tasks) if c["attempts"]]
    if any(attempt.get("compactions") is None for attempt in first):
        return {"unavailable": "the published arm's export does not count its compactions"}
    quiet = same = 0
    for cell in arm_cells(exports, ARMS["published"], tasks):
        attempt = cell["attempts"][0] if cell["attempts"] else None
        twin = reference.get((cell["task_id"], cell["seed"]))
        if attempt is None or twin is None or attempt["compactions"] != 0:
            continue
        quiet += 1
        keys = ("logical_cached_tokens", "generated_tokens")
        same += all(attempt.get(key) == twin.get(key) for key in keys)
    return {"first_attempts_without_eviction": quiet, "same_transcript_length_and_generated_tokens": same}


def build(exports):
    dev19 = sorted({c["task_id"] for c in exports[FIRST.format("core")]})
    dev38 = sorted({c["task_id"] for c in exports[SECOND.format("recovery")]})
    if set(dev19) & set(dev38) or (len(dev19), len(dev38)) != (19, 38):
        raise ValueError("Expected the 19 first tasks and the 38 confirmation tasks")
    scopes = {"dev57": dev19 + dev38, "dev19": dev19, "dev38": dev38}
    return {
        "design": "documents/records/qwen9b/a6000-published-schedule-design.md",
        "bootstrap": {"draws": DRAWS, "seed": SEED},
        "exports": sorted(exports),
        "declared_oracle": declared(exports, scopes["dev57"], "oracle_success", "dev57"),
        "descriptive": {
            scope: {
                "declared_comparisons_oracle_unadjusted": declared(exports, tasks, "oracle_success", scope),
                "declared_comparisons_first_attempt_unadjusted": declared(
                    exports, tasks, "single_attempt_success", scope
                ),
                "other_oracle": [
                    contrast(exports, ARMS, left, right, "oracle_success", tasks, draws=DRAWS, seed=SEED)
                    for left, right in DESCRIPTIVE
                ],
                "published_first_attempts_against_full_cache": full_cache_twins(exports, tasks),
                "arms": {
                    arm: summary(cells) for arm in ARMS if (cells := arm_cells(exports, ARMS[arm], tasks))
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
    record = build(load_exports(args.exports))
    args.output.write_text(json.dumps(record, indent=1) + "\n")
    for row in record["declared_oracle"]:
        shown = ("difference", "task_ci95", "family_ci95", "holm_p", "supported_after_holm", "unavailable")
        print(row["id"], row["scope"], row["left_arm"], "minus", row["right_arm"],
              {key: row[key] for key in shown if key in row})


if __name__ == "__main__":
    main()
