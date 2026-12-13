"""Declared analysis of the retry arms on the 38 confirmation tasks, R1 to R4.

Design: documents/records/qwen9b/a6000-dev38-retry-arms-design.md. Committed before any score
of the study was read. Reads scored slim exports only. Every portfolio is an oracle upper
bound: it assumes the passing attempt can be picked, which no deployed agent can do.
"""

import argparse
import json
from pathlib import Path
from statistics import mean, median

from report_retry_mix import attempts, complete, curves, merged, restrict

from comet.declared import adjudicate, compare, load_exports
from comet.portfolio import best_of

DRAWS, SEED = 10000, 20261208
ARMS = ("full", "never", "fixed", "dynamic")
ONCE = {
    "full_once": "full",
    "agentkv_50_never_once": "never",
    "agentkv_50_fixed_once": "fixed",
    "agentkv_50_dynamic_once": "dynamic",
}
FIRST = {
    "full_best_of_n": "full",
    "agentkv_50_never": "never",
    "agentkv_50_fixed": "fixed",
    "agentkv_50_dynamic": "dynamic",
}
# This study, on the rented host; and the cluster's attempts on the 19 first tasks.
RENTED = {"a6000r-dev38-retry-arms-v1": ONCE}
CLUSTER_19 = {"a6000-dev19-core-v1": FIRST, "a6000-dev19-retry-v1": ONCE}
# Cluster attempts on the 38 tasks: the two arms repeated here, and the reference seeds.
CLUSTER_38_SAME_SEEDS = {
    "a6000-dev38-retry-v1": {"full_once": "full", "agentkv_50_dynamic_once": "dynamic"}
}
CLUSTER_38_REFERENCE = {"a6000-dev38-recovery-v1": FIRST}
# Identifier, rebuilt arm, rebuilt attempts, never-rebuild attempts at equal occupied KV.
DECLARED = [
    ("R1", "fixed", 1, 2),
    ("R2", "fixed", 2, 4),
    ("R3", "dynamic", 1, 2),
    ("R4", "dynamic", 2, 4),
]


def side_by_side(*arm_pools):
    """Pools of disjoint task sets as one; a task keeps the attempts of its own host."""
    result = {arm: {} for arm in ARMS}
    for part in arm_pools:
        for arm in ARMS:
            if set(result[arm]) & set(part[arm]):
                raise ValueError(f"A task of arm {arm} appears on two hosts")
            result[arm].update(part[arm])
    return result


def comparisons(arm_pools):
    return [
        {
            "id": name,
            "expected_sign": 1,
            **compare(
                best_of(arm_pools, {arm: rebuilt}),
                best_of(arm_pools, {"never": never}),
                draws=DRAWS,
                seed=SEED,
            ),
        }
        for name, arm, rebuilt, never in DECLARED
    ]


def first_attempts(cells, conditions):
    return {
        (conditions[c["condition"]["id"]], c["task_id"], c["seed"]): c["attempts"][0]
        for c in cells
        if c["condition"]["id"] in conditions
    }


def attempts_of(exports, sources):
    """First attempts by (arm, task, seed), each export read with its own condition names."""
    result = {}
    for label, conditions in sources.items():
        found = first_attempts(exports[label], conditions)
        if set(result) & set(found):
            raise ValueError(f"Export {label} repeats an attempt of another export")
        result.update(found)
    return result


def decode_rates(rows):
    """Decode tokens per second of the attempts that recorded both quantities."""
    return [
        a["decode_tokens"] / a["decode_seconds"]
        for a in rows
        if a.get("decode_seconds") and a.get("decode_tokens") is not None
    ]


def host_comparison(exports, rented, cluster):
    """The two arms run on both hosts at the same seeds, on the same tasks."""
    here = attempts_of(exports, RENTED)
    there = attempts_of(exports, CLUSTER_38_SAME_SEEDS)
    result = {}
    for arm in next(iter(CLUSTER_38_SAME_SEEDS.values())).values():
        keys = sorted(key for key in there if key[0] == arm)
        if not keys or set(keys) != {key for key in here if key[0] == arm}:
            raise ValueError(f"Arm {arm} lacks an attempt on one host")
        rates = {
            "rented": decode_rates([here[k] for k in keys]),
            "cluster": decode_rates([there[k] for k in keys]),
        }
        result[arm] = {
            "attempts": len(keys),
            "rented_passing": sum(here[key]["success"] for key in keys),
            "cluster_passing": sum(there[key]["success"] for key in keys),
            "cells_that_differ": sum(here[key]["success"] != there[key]["success"] for key in keys),
            "rented_minus_cluster": compare(
                best_of(rented, {arm: 1}), best_of(cluster, {arm: 1}), draws=DRAWS, seed=SEED
            ),
            "rented_mean_seconds": mean(here[key]["elapsed_seconds"] for key in keys),
            "cluster_mean_seconds": mean(there[key]["elapsed_seconds"] for key in keys),
            **{
                f"{host}_decode_tokens_per_second": median(r) if r else None
                for host, r in rates.items()
            },
            **{f"{host}_attempts_with_decode_rate": len(r) for host, r in rates.items()},
        }
    return result


def four_against_eight(arm_pools):
    return {
        f"{arm}_minus_never": compare(
            best_of(arm_pools, {arm: 4}), best_of(arm_pools, {"never": 8}), draws=DRAWS, seed=SEED
        )
        for arm in ("fixed", "dynamic")
    }


def reported_success(attempt):
    action = (attempt["turns"][-1].get("action") or "") if attempt.get("turns") else ""
    stated_failure = 'status="fail"' in action or "status='fail'" in action
    return attempt["status"] == "completed" and "complete_task(" in action and not stated_failure


def self_report_curve(by_key, limit):
    """Attempts in seed order; keep the first that reports success, else the last one."""
    by_task = {}
    for (arm, task, seed), attempt in sorted(by_key.items()):
        by_task.setdefault(arm, {}).setdefault(task, []).append(attempt)
    result = {}
    for arm, tasks in by_task.items():
        result[arm] = {}
        for k in range(1, limit + 1):
            kept = [
                next((a for a in rows[:k] if reported_success(a)), rows[:k][-1])
                for rows in tasks.values()
            ]
            result[arm][k] = mean(bool(a["success"]) for a in kept)
    return result


def costs(arm_pools, by_key):
    record = attempts(arm_pools)
    peaks = {}
    for (arm, _, _), attempt in by_key.items():
        # Exports of the earliest studies carry no memory fields.
        if attempt.get("peak_kv_bytes") is not None:
            peaks.setdefault(arm, []).append(attempt["peak_kv_bytes"])
    for arm, row in record.items():
        total = row["attempts"] * row["mean_seconds"]
        row["attempt_seconds_per_passing_attempt"] = (
            total / row["passing"] if row["passing"] else None
        )
        row["attempts_with_peak_kv"] = len(peaks.get(arm, []))
        row["mean_peak_kv_bytes"] = mean(peaks[arm]) if peaks.get(arm) else None
    return record


def against_full(arm_pools):
    """Each compressed arm against full cache at the two tiers of the declared comparisons."""
    tiers = {
        "one_full_attempt": (1, {"never": 2, "fixed": 1, "dynamic": 1}),
        "two_full_attempts": (2, {"never": 4, "fixed": 2, "dynamic": 2}),
    }
    return {
        tier: {
            f"{arm}_minus_full": compare(
                best_of(arm_pools, {arm: count}),
                best_of(arm_pools, {"full": full}),
                draws=DRAWS,
                seed=SEED,
            )
            for arm, count in counts.items()
        }
        for tier, (full, counts) in tiers.items()
    }


def build_record(exports, sizes=(19, 38)):
    cluster19, rented = merged(exports, CLUSTER_19), merged(exports, RENTED)
    complete(cluster19, dict.fromkeys(ARMS, 8))
    complete(rented, dict.fromkeys(ARMS, 5))
    if (len(cluster19["full"]), len(rented["full"])) != tuple(sizes):
        raise ValueError(
            f"The declared comparisons cover {sizes[0]} cluster and {sizes[1]} rented tasks"
        )
    within_host = side_by_side(cluster19, rented)
    same_seeds = merged(exports, CLUSTER_38_SAME_SEEDS)
    complete(same_seeds, dict.fromkeys(same_seeds, 5))
    if any(set(pool) != set(rented["full"]) for pool in same_seeds.values()):
        raise ValueError("The host comparison needs the cluster's attempts on every rented task")
    # Eight attempts on the 38 tasks exist only by adding the cluster's reference seeds.
    mixed38 = merged(exports, {**RENTED, **CLUSTER_38_REFERENCE})
    complete(mixed38, dict.fromkeys(ARMS, 8))
    rented_attempts, cluster_attempts = (
        attempts_of(exports, RENTED),
        attempts_of(exports, CLUSTER_19),
    )
    return {
        "design": "documents/records/qwen9b/a6000-dev38-retry-arms-design.md",
        "bootstrap": {"draws": DRAWS, "seed": SEED},
        "exports": sorted(exports),
        "tasks": {"dev19_cluster": sizes[0], "dev38_rented": sizes[1]},
        "declared": adjudicate(comparisons(within_host)),
        "subsets": {"dev19_cluster": comparisons(cluster19), "dev38_rented": comparisons(rented)},
        "host_comparison": host_comparison(
            exports, restrict(rented, set(same_seeds["full"])), same_seeds
        ),
        "four_against_eight": {
            "dev19_cluster": four_against_eight(cluster19),
            "dev57_mixed_hosts": {
                **four_against_eight(side_by_side(cluster19, mixed38)),
                "tasks_mixing_hosts": len(mixed38["full"]),
            },
        },
        "best_of_k": {
            "dev19_cluster": curves(cluster19, ARMS, 8),
            "dev38_rented": curves(rented, ARMS, 5),
        },
        "against_full": against_full(within_host),
        "self_report": {
            "dev19_cluster": self_report_curve(cluster_attempts, 8),
            "dev38_rented": self_report_curve(rented_attempts, 5),
        },
        "costs": {
            "dev19_cluster": costs(cluster19, cluster_attempts),
            "dev38_rented": costs(rented, rented_attempts),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("exports", type=Path, nargs="+")
    args = parser.parse_args()
    record = build_record(load_exports(args.exports))
    args.output.write_text(json.dumps(record, indent=1) + "\n")
    for row in record["declared"]:
        shown = ("difference", "task_ci95", "family_ci95", "holm_p", "supported_after_holm")
        print(row["id"], {key: row[key] for key in shown})


if __name__ == "__main__":
    main()
