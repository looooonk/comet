import pytest

from comet.declared import adjudicate, compare, task_means
from comet.family_bootstrap import paired_family_difference


def cells(solved_by_task, seeds=(17, 29)):
    return {(task, seed): seed in solved for task, solved in solved_by_task.items() for seed in seeds}


def test_task_means_average_seeds_and_refuse_incomplete_or_unscored_cells():
    assert task_means(cells({"a_1": {17}, "b_1": {17, 29}})) == {"a_1": 0.5, "b_1": 1.0}
    with pytest.raises(ValueError, match="every seed"):
        task_means({("a_1", 17): True, ("b_1", 29): False})
    with pytest.raises(ValueError, match="Unscored"):
        task_means({("a_1", 17): None})


def test_compare_matches_the_family_bootstrap_on_cell_outcomes():
    left = cells({"a_1": {17, 29}, "a_2": {17}, "b_1": set(), "b_2": {29}, "c_1": {17}})
    right = cells({"a_1": set(), "a_2": set(), "b_1": {17}, "b_2": {29}, "c_1": set()})
    row = compare(task_means(left), task_means(right), draws=2000, seed=3)
    reference = paired_family_difference(left, right, draws=2000, seed=3)
    assert row["difference"] == pytest.approx(reference["difference"]) == pytest.approx(0.3)
    assert row["family_ci95"] == reference["ci95"]
    assert (row["tasks"], row["families"]) == (5, 3)
    assert row["tasks_gained"] == ["a_1", "a_2", "c_1"] and row["tasks_lost"] == ["b_1"]
    assert row["task_ci95"][0] <= row["difference"] <= row["task_ci95"][1]
    assert 1 / 2000 <= row["family_p"] <= 1
    with pytest.raises(ValueError, match="same nonempty"):
        compare({"a_1": 1.0}, {"b_1": 1.0})


def row(name, low, high, p, sign=0):
    return {"id": name, "task_ci95": [low, high], "family_ci95": [low, high], "family_p": p,
            "expected_sign": sign}


def test_holm_adjustment_is_monotone_and_support_needs_both_intervals_and_the_direction():
    rows = [row("a", 0.02, 0.2, 0.004), row("b", -0.1, 0.1, 0.6), row("c", 0.01, 0.2, 0.02),
            row("d", -0.2, -0.02, 0.01, sign=+1), row("e", 0.01, 0.3, 0.03, sign=+1)]
    result = {r["id"]: r for r in adjudicate(rows)}
    assert [result[k]["holm_p"] for k in "adceb"] == pytest.approx([0.02, 0.04, 0.06, 0.06, 0.6])
    assert result["a"]["supported"] and result["a"]["supported_after_holm"]
    assert result["c"]["supported"] and not result["c"]["supported_after_holm"]
    assert not result["b"]["supported"]
    # A difference against the declared direction is not support, whatever its interval.
    assert not result["d"]["supported"] and not result["d"]["supported_after_holm"]
    assert result["e"]["supported"] and not result["e"]["supported_after_holm"]
    assert "holm_p" not in rows[0]
    mixed = {**row("f", 0.02, 0.2, 0.001), "family_ci95": [-0.01, 0.2]}
    assert not adjudicate([mixed])[0]["supported"]


def export(path, run, rows):
    import gzip
    import json

    cells = [
        {"task_id": task, "seed": seed, "condition": {"id": condition}, "oracle_success": solved}
        for condition, task, seed, solved in rows
    ]
    with gzip.open(path, "wt") as stream:
        json.dump({"run": run, "cells": cells}, stream)
    return path


def test_exports_are_read_by_label_and_arms_must_cover_their_tasks(tmp_path):
    from comet.declared import arm_cells, contrast, load_exports

    grid = [(task, seed) for task in ("a_1", "a_2", "b_1") for seed in (17, 29)]
    covered = [(task, seed) for task, seed in grid if task != "a_2"]
    first = export(tmp_path / "one.gz", "one", [("x", t, s, True) for t, s in grid])
    second = export(tmp_path / "two.gz", "two", [("y", t, s, t == "b_1") for t, s in covered])
    exports = load_exports([first, second])
    assert sorted(exports) == ["one", "two"] and len(exports["one"]) == 6
    with pytest.raises(ValueError, match="twice"):
        load_exports([first, first])
    arms = {"x": [("one", "x")], "y": [("two", "y")], "none": [("three", "x")]}
    tasks = ["a_1", "a_2", "b_1"]
    assert len(arm_cells(exports, arms["x"], tasks)) == 6
    assert len(arm_cells(exports, arms["x"], tasks[:1])) == 2
    assert arm_cells(exports, arms["y"], tasks) == [] and arm_cells(exports, arms["none"], tasks) == []
    row = contrast(exports, arms, "x", "y", "oracle_success", ["a_1", "b_1"], draws=200, seed=1)
    assert (row["left_arm"], row["right_arm"], row["difference"]) == ("x", "y", 0.5)
    assert row["tasks_gained"] == ["a_1"] and (row["tasks"], row["families"]) == (2, 2)
    missing = contrast(exports, arms, "x", "y", "oracle_success", tasks, draws=200, seed=1)
    assert missing == {"left_arm": "x", "right_arm": "y", "metric": "oracle_success", "unavailable": "y"}
    doubled = {**arms, "x": [("one", "x"), ("one", "x")]}
    with pytest.raises(ValueError, match="more than one cell"):
        contrast(exports, doubled, "x", "y", "oracle_success", ["a_1", "b_1"], draws=200, seed=1)
