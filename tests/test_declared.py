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
