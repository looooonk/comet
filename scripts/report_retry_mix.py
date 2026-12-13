"""Declared analysis of the RTX A6000 retry-mix study, F1 to F6.

Design: documents/records/qwen9b/a6000-retry-mix-design.md. Committed before any cell of the
study existed. Reads scored slim exports only. Every portfolio is an oracle upper bound: it
assumes the passing attempt can be picked, which no deployed agent can do.
"""

import argparse
import gzip
import json
from pathlib import Path
from statistics import mean

from comet.declared import adjudicate, compare
from comet.portfolio import best_of, pools, within_budget

DRAWS, SEED, ORDERS = 10000, 20261116, 2000
# The declared comparisons use only cells that did not exist when the design was committed.
NEW = {
    "a6000-dev38-retry-v1": {"full_once": "full", "agentkv_50_dynamic_once": "dynamic"},
    "a6000-dev38-retry-hot-v1": {"full_hot_once": "hot"},
}
# First attempts of earlier studies, for the descriptive eight-seed curves only.
EARLIER = {
    "a6000-dev38-recovery-v1": {"full_best_of_n": "full", "agentkv_50_dynamic": "dynamic"},
    "a6000-dev19-core-v1": {"full_best_of_n": "full", "agentkv_50_dynamic": "dynamic"},
    "a6000-dev19-retry-v1": {"full_once": "full", "agentkv_50_dynamic_once": "dynamic"},
}
MIX, ALTERNATING = {"full": 2, "dynamic": 2}, ["full", "dynamic", "full", "dynamic"]


def budgeted(order, seconds):
    return lambda p: within_budget(p, order, seconds, draws=ORDERS, seed=SEED)


# Identifier, left portfolio, right portfolio, expected sign (0 when none was declared).
DECLARED = [
    ("F1", lambda p: best_of(p, MIX), lambda p: best_of(p, {"full": 4}), +1),
    ("F2", budgeted(ALTERNATING, 120), budgeted(["full"] * 4, 120), +1),
    ("F3", lambda p: best_of(p, MIX), lambda p: best_of(p, {"full": 2, "hot": 2}), 0),
    ("F4", lambda p: best_of(p, {"full": 2, "hot": 2}), lambda p: best_of(p, {"full": 4}), 0),
    ("F5", lambda p: best_of(p, MIX), lambda p: best_of(p, {"dynamic": 4}), 0),
    ("F6", lambda p: best_of(p, {"dynamic": 4}), lambda p: best_of(p, {"full": 4}), 0),
]


def merged(exports, sources):
    result = {}
    for label, arms in sources.items():
        for arm, tasks in pools(exports.get(label, []), arms).items():
            for task, seeds in tasks.items():
                kept = result.setdefault(arm, {}).setdefault(task, {})
                if set(kept) & set(seeds):
                    raise ValueError(f"Seed reused for {arm} on {task}")
                kept.update(seeds)
    return result


def restrict(arm_pools, tasks):
    return {arm: {t: s for t, s in pool.items() if t in tasks} for arm, pool in arm_pools.items()}


def complete(arm_pools, seeds_needed):
    for arm, count in seeds_needed.items():
        short = [t for t, seeds in arm_pools.get(arm, {}).items() if len(seeds) != count]
        if short or not arm_pools.get(arm):
            raise ValueError(f"Arm {arm} needs {count} scored seeds on every task: {short[:3]}")


def rate(values):
    return mean(values.values())


def curves(arm_pools, arms, limit):
    return {
        arm: {k: rate(best_of(arm_pools, {arm: k})) for k in range(1, limit + 1)} for arm in arms
    }


def attempts(arm_pools):
    record = {}
    for arm, pool in arm_pools.items():
        rows = [attempt for seeds in pool.values() for attempt in seeds.values()]
        record[arm] = {
            "attempts": len(rows),
            "passing": sum(success for _, success in rows),
            "mean_seconds": mean(seconds for seconds, _ in rows),
            "tasks_solved_at_least_once": sorted(t for t, s in pool.items() if any(ok for _, ok in s.values())),
            "tasks_solved_every_time": sorted(t for t, s in pool.items() if all(ok for _, ok in s.values())),
        }
    return record


def descriptive(arm_pools, limit, budgets):
    orders = {
        "full_only": ["full"] * limit,
        "dynamic_only": ["dynamic"] * limit,
        "full_first_alternating": (["full", "dynamic"] * limit)[:limit],
        "dynamic_first_alternating": (["dynamic", "full"] * limit)[:limit],
    }
    pairs = [(a, a) for a in range(1, limit // 2 + 1)]
    return {
        "attempts": attempts(arm_pools),
        "best_of_k": curves(arm_pools, ("full", "dynamic"), limit),
        "mixes": {f"{a}_full_{b}_dynamic": rate(best_of(arm_pools, {"full": a, "dynamic": b})) for a, b in pairs},
        "within_budget": {
            str(seconds): {name: rate(budgeted(order, seconds)(arm_pools)) for name, order in orders.items()}
            for seconds in budgets
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("exports", type=Path, nargs="+")
    args = parser.parse_args()
    exports = {}
    for path in args.exports:
        with gzip.open(path) as stream:
            data = json.load(stream)
        exports[data["run"]] = data["cells"]
    new = merged(exports, NEW)
    complete(new, {"full": 5, "dynamic": 5, "hot": 4})
    tasks = sorted(new["full"])
    if len(tasks) != 38:
        raise ValueError("The declared comparisons cover the 38 confirmation tasks")
    rows = [
        {"id": name, "expected_sign": sign, **compare(left(new), right(new), draws=DRAWS, seed=SEED)}
        for name, left, right, sign in DECLARED
    ]
    record = {
        "design": "documents/records/qwen9b/a6000-retry-mix-design.md",
        "bootstrap": {"draws": DRAWS, "seed": SEED, "seed_orders_per_task": ORDERS},
        "exports": sorted(exports),
        "declared": adjudicate(rows),
        "new_seeds_dev38": {
            **descriptive({a: new[a] for a in ("full", "dynamic")}, 4, (120, 240)),
            "hot": {"attempts": attempts({"hot": new["hot"]})["hot"], "best_of_k": curves(new, ("hot",), 4)["hot"],
                    "2_full_2_hot": rate(best_of(new, {"full": 2, "hot": 2}))},
        },
    }
    every = merged(exports, {**NEW, **EARLIER})
    every.pop("hot")
    scopes = {"dev38": set(tasks), "dev19": set(every["full"]) - set(tasks), "dev57": set(every["full"])}
    record["eight_seeds"] = {}
    for scope, chosen in scopes.items():
        scoped = restrict(every, chosen)
        if chosen and all(len(s) == 8 for pool in scoped.values() for s in pool.values()):
            record["eight_seeds"][scope] = {
                "tasks": len(chosen), **descriptive(scoped, 8, (120, 240, 480)),
                "mix_minus_full_only": {
                    f"{k}_attempts": compare(best_of(scoped, {"full": k // 2, "dynamic": k // 2}),
                                             best_of(scoped, {"full": k}), draws=DRAWS, seed=SEED)
                    for k in (2, 4, 8)
                },
            }
    args.output.write_text(json.dumps(record, indent=1) + "\n")
    for row in record["declared"]:
        shown = ("difference", "task_ci95", "family_ci95", "holm_p", "supported_after_holm")
        print(row["id"], {key: row[key] for key in shown})


if __name__ == "__main__":
    main()
