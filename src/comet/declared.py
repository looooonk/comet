"""Pre-declared paired comparisons: task and family intervals, Holm adjustment, support.

A comparison is the mean of per-task differences. It counts as supported only when both the
task-resampled and the family-resampled 95% intervals exclude zero, in the declared direction
when one was declared. An interval that includes zero is unresolved, not equivalence.
"""

from __future__ import annotations

import random

from comet.analysis.statistics import _bootstrap, _quantile
from comet.family_bootstrap import family_interval


def task_means(outcomes: dict[tuple[str, int], bool]) -> dict[str, float]:
    """Per-task success share over seeds, from scored (task, seed) cells."""
    if any(not isinstance(value, bool) for value in outcomes.values()):
        raise ValueError("Unscored cells cannot be compared")
    tasks = sorted({task for task, _ in outcomes})
    seeds = sorted({seed for _, seed in outcomes})
    if len(outcomes) != len(tasks) * len(seeds):
        raise ValueError("Each task needs every seed")
    return {task: sum(outcomes[(task, seed)] for seed in seeds) / len(seeds) for task in tasks}


def compare(
    left: dict[str, float], right: dict[str, float], *, draws: int = 10000, seed: int = 0
) -> dict:
    """Left-minus-right mean over tasks, with both intervals and a two-sided family p-value."""
    if set(left) != set(right) or not left:
        raise ValueError("Both sides need the same nonempty set of tasks")
    differences = {task: left[task] - right[task] for task in sorted(left)}
    family = family_interval(differences, draws=draws, seed=seed)
    boot = _bootstrap(list(differences.values()), random.Random(seed), draws)
    tail = min(family["draws_at_or_below_zero"], family["draws_at_or_above_zero"])
    return {
        "difference": family["difference"],
        "left": sum(left.values()) / len(left),
        "right": sum(right.values()) / len(right),
        "task_ci95": [_quantile(boot, 0.025), _quantile(boot, 0.975)],
        "family_ci95": family["ci95"],
        # A bootstrap cannot report a p-value below one draw.
        "family_p": max(min(1.0, 2 * tail / draws), 1 / draws),
        "tasks": family["tasks"],
        "families": family["families"],
        "tasks_gained": family["tasks_gained"],
        "tasks_lost": family["tasks_lost"],
    }


def _excludes_zero(interval: list[float], expected_sign: int) -> bool:
    low, high = interval
    return (low > 0 and expected_sign >= 0) or (high < 0 and expected_sign <= 0)


def adjudicate(rows: list[dict], *, alpha: float = 0.05) -> list[dict]:
    """Add Holm-adjusted p-values and support flags to compared rows with an `expected_sign`."""
    order = sorted(range(len(rows)), key=lambda index: rows[index]["family_p"])
    adjusted, running = [dict(row) for row in rows], 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (len(rows) - rank) * rows[index]["family_p"]))
        adjusted[index]["holm_p"] = running
    for row in adjusted:
        sign = row["expected_sign"]
        row["supported"] = _excludes_zero(row["task_ci95"], sign) and _excludes_zero(
            row["family_ci95"], sign
        )
        row["supported_after_holm"] = row["supported"] and row["holm_p"] < alpha
    return adjusted
