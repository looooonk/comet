"""Retry portfolios composed offline from independent single attempts.

Each attempt ran from the task's initial state with its own budget. A portfolio draws attempts
of named arms at distinct cell seeds, because attempts of different arms at one seed share their
sampling stream. Success is oracle: any attempt of the portfolio passes. Evaluator outcomes are
read after execution only; nothing here selects or stops an attempt online.
"""

from __future__ import annotations

import random
from itertools import combinations

Attempt = tuple[float, bool]
Pool = dict[str, dict[int, Attempt]]


def pools(cells: list[dict], arms: dict[str, str]) -> dict[str, Pool]:
    """First attempts by arm, task and seed; `arms` maps condition IDs to arm names."""
    result: dict[str, Pool] = {name: {} for name in arms.values()}
    for cell in cells:
        name = arms.get(cell["condition"]["id"])
        if name is None:
            continue
        if not cell["attempts"]:
            raise ValueError("A cell without an attempt cannot be left out of a portfolio")
        attempt = cell["attempts"][0]
        if attempt["success"] is None:
            raise ValueError("Unscored attempts cannot enter a portfolio")
        seeds = result[name].setdefault(cell["task_id"], {})
        if cell["seed"] in seeds:
            raise ValueError("One attempt per arm, task and seed")
        seeds[cell["seed"]] = (float(attempt["elapsed_seconds"]), bool(attempt["success"]))
    return result


def _tasks(arm_pools: dict[str, Pool], arms) -> list[str]:
    """Tasks of a portfolio; every arm must cover the same ones so none drops out silently."""
    covered = [set(arm_pools[arm]) for arm in arms]
    if any(tasks != covered[0] for tasks in covered) or not covered[0]:
        raise ValueError("Every arm of a portfolio needs the same nonempty set of tasks")
    return sorted(covered[0])


def _assignments(available: list[tuple[str, int, list[int]]], used: frozenset = frozenset()):
    if not available:
        yield []
        return
    (arm, count, seeds), rest = available[0], available[1:]
    for chosen in combinations([seed for seed in seeds if seed not in used], count):
        for tail in _assignments(rest, used | set(chosen)):
            yield [(arm, seed) for seed in chosen] + tail


def best_of(arm_pools: dict[str, Pool], counts: dict[str, int]) -> dict[str, float]:
    """Per-task share of seed assignments in which any of the portfolio's attempts passes.

    Exact: every way to give each arm its number of attempts at mutually distinct seeds.
    """
    result = {}
    for task in _tasks(arm_pools, counts):
        available = [(arm, count, sorted(arm_pools[arm][task])) for arm, count in counts.items()]
        total = solved = 0
        for assignment in _assignments(available):
            total += 1
            solved += any(arm_pools[arm][task][seed][1] for arm, seed in assignment)
        if not total:
            raise ValueError(f"Task {task} has too few distinct seeds for this portfolio")
        result[task] = solved / total
    return result


def within_budget(
    arm_pools: dict[str, Pool],
    order: list[str],
    budget_seconds: float,
    *,
    draws: int = 2000,
    seed: int = 0,
) -> dict[str, float]:
    """Per-task oracle success of sequential attempts sharing one wall-clock budget.

    Attempts follow `order`, whose length is the attempt limit, each at a seed no earlier attempt
    used. An attempt is charged its recorded seconds. One that does not fit in what is left fails
    and ends the portfolio, as a timeout does. Seeds are sampled, not enumerated, from a stream
    that depends on the task alone, so a task's value does not change with the tasks beside it.
    """
    result = {}
    for task in _tasks(arm_pools, set(order)):
        rng = random.Random(f"{seed}:{task}")
        solved = 0
        for _ in range(draws):
            used, left = set(), budget_seconds
            for arm in order:
                free = sorted(set(arm_pools[arm][task]) - used)
                if not free:
                    raise ValueError(f"Task {task} has too few distinct seeds for this order")
                pick = rng.choice(free)
                used.add(pick)
                elapsed, success = arm_pools[arm][task][pick]
                if elapsed > left:
                    break
                if success:
                    # Later attempts cannot change an any-attempt outcome; this stops no real run.
                    solved += 1
                    break
                left -= elapsed
        result[task] = solved / draws
    return result
