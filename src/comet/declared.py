"""Pre-declared paired comparisons: task and family intervals, Holm adjustment, support.

A comparison is the mean of per-task differences. It counts as supported only when both the
task-resampled and the family-resampled 95% intervals exclude zero, in the declared direction
when one was declared. An interval that includes zero is unresolved, not equivalence.
"""

from __future__ import annotations

import gzip
import json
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


def load_exports(paths) -> dict[str, list[dict]]:
    """Cells of scored compact exports by run label; a label may be given only once."""
    exports = {}
    for path in paths:
        with gzip.open(path) as stream:
            data = json.load(stream)
        if data["run"] in exports:
            raise ValueError(f"Export {data['run']} given twice")
        exports[data["run"]] = data["cells"]
    return exports


def arm_cells(exports: dict, arm: list[tuple[str, str]], tasks) -> list[dict]:
    """Cells of an arm, given as (export label, condition ID) pairs, if it covers the tasks."""
    cells = [
        cell
        for label, condition in arm
        for cell in exports.get(label, [])
        if cell["condition"]["id"] == condition and cell["task_id"] in tasks
    ]
    return cells if {cell["task_id"] for cell in cells} == set(tasks) else []


def contrast(
    exports: dict, arms: dict, left: str, right: str, field: str, tasks, *, draws: int, seed: int
) -> dict:
    """Compare two named arms on one scored field, or name the arm that lacks cells."""
    sides = []
    for name in (left, right):
        cells = arm_cells(exports, arms[name], tasks)
        if not cells:
            return {"left_arm": left, "right_arm": right, "metric": field, "unavailable": name}
        outcomes = {(c["task_id"], c["seed"]): c[field] for c in cells}
        if len(outcomes) != len(cells):
            raise ValueError(f"Arm {name} has more than one cell for a task and seed")
        sides.append(task_means(outcomes))
    row = compare(*sides, draws=draws, seed=seed)
    return {"left_arm": left, "right_arm": right, "metric": field, **row}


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
