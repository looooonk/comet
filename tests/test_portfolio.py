import pytest

from comet.portfolio import best_of, pools, within_budget


def cell(task, seed, condition, seconds, success, attempts=1):
    first = {"elapsed_seconds": seconds, "success": success}
    later = [{"elapsed_seconds": 1.0, "success": True}] * (attempts - 1)
    return {"task_id": task, "seed": seed, "condition": {"id": condition},
            "attempts": [first, *later]}


ARMS = {"full_once": "full", "full_best_of_n": "full", "agentkv_50_dynamic_once": "dynamic"}


def test_pools_take_first_attempts_only_and_refuse_duplicates_or_unscored_attempts():
    built = pools(
        [cell("a_1", 1, "full_best_of_n", 30, False, attempts=2),
         cell("a_1", 2, "full_once", 20, True),
         cell("a_1", 1, "agentkv_50_dynamic_once", 50, True),
         cell("a_1", 1, "rkv_50_never", 50, True)],
        ARMS,
    )
    assert built == {"full": {"a_1": {1: (30.0, False), 2: (20.0, True)}},
                     "dynamic": {"a_1": {1: (50.0, True)}}}
    with pytest.raises(ValueError, match="One attempt"):
        pools([cell("a_1", 1, "full_once", 1, True), cell("a_1", 1, "full_best_of_n", 1, True)], ARMS)
    with pytest.raises(ValueError, match="Unscored"):
        pools([cell("a_1", 1, "full_once", 1, None)], ARMS)
    with pytest.raises(ValueError, match="without an attempt"):
        pools([{**cell("a_1", 1, "full_once", 1, True), "attempts": []}], ARMS)


FULL = {"t_1": {1: (10.0, True), 2: (10.0, False), 3: (10.0, False), 4: (10.0, False)}}
DYNAMIC = {"t_1": {1: (20.0, False), 2: (20.0, True), 3: (20.0, False), 4: (20.0, False)}}


def test_best_of_enumerates_distinct_seeds_exactly():
    both = {"full": FULL, "dynamic": DYNAMIC}
    assert best_of(both, {"full": 1}) == {"t_1": 1 / 4}
    assert best_of(both, {"full": 2}) == {"t_1": 3 / 6}
    # Twelve ordered pairs of distinct seeds; full passes at seed 1, dynamic at seed 2.
    assert best_of(both, {"full": 1, "dynamic": 1}) == {"t_1": 5 / 12}
    # Six splits of the four seeds; only full at {2, 3} or {2, 4} leaves both passes unused.
    assert best_of(both, {"full": 2, "dynamic": 2}) == {"t_1": 4 / 6}
    with pytest.raises(ValueError, match="too few"):
        best_of(both, {"full": 3, "dynamic": 2})


def test_arms_with_disjoint_seeds_combine_freely():
    hot = {"t_1": {9: (10.0, True), 10: (10.0, False)}}
    assert best_of({"full": FULL, "hot": hot}, {"full": 1, "hot": 1}) == {"t_1": 5 / 8}


def test_within_budget_charges_attempts_and_ends_at_the_first_that_does_not_fit():
    slow = {"t_1": {1: (70.0, False), 2: (70.0, True)}}
    one = within_budget({"full": slow}, ["full", "full"], 100, draws=400, seed=1)["t_1"]
    two = within_budget({"full": slow}, ["full", "full"], 140, draws=400, seed=1)["t_1"]
    assert 0.4 < one < 0.6 and two == 1.0
    assert within_budget({"full": slow}, ["full"], 60, draws=50, seed=1) == {"t_1": 0.0}
    again = within_budget({"full": slow}, ["full", "full"], 100, draws=400, seed=1)["t_1"]
    assert again == one


def test_a_portfolio_refuses_arms_that_cover_different_tasks():
    partial = {"full": {**FULL, "u_1": FULL["t_1"]}, "dynamic": DYNAMIC}
    with pytest.raises(ValueError, match="same nonempty set of tasks"):
        best_of(partial, {"full": 1, "dynamic": 1})
    with pytest.raises(ValueError, match="same nonempty set of tasks"):
        within_budget(partial, ["full", "dynamic"], 100, draws=5)
    assert best_of(partial, {"full": 1}) == {"t_1": 1 / 4, "u_1": 1 / 4}


def test_within_budget_draws_seeds_uniformly_when_arms_overlap_in_part():
    narrow = {"t_1": {1: (10.0, False), 2: (10.0, False)}}
    wide = {"t_1": {s: (10.0, s == 2) for s in (1, 2, 3, 4)}}
    both = {"narrow": narrow, "wide": wide}
    sampled = within_budget(both, ["narrow", "wide"], 100, draws=6000, seed=4)["t_1"]
    # Six ordered assignments of distinct seeds; one gives the wide arm its passing seed.
    assert sampled == pytest.approx(best_of(both, {"narrow": 1, "wide": 1})["t_1"], abs=0.02)
    assert best_of(both, {"narrow": 1, "wide": 1}) == {"t_1": 1 / 6}


def test_within_budget_gives_a_task_the_same_value_whatever_tasks_are_beside_it():
    alone = within_budget({"full": FULL}, ["full", "full"], 15, draws=300, seed=5)
    beside = within_budget({"full": {"a_1": FULL["t_1"], **FULL}}, ["full", "full"], 15, draws=300, seed=5)
    assert beside["t_1"] == alone["t_1"]


def test_within_budget_never_reuses_a_seed_across_arms():
    full = {"t_1": {1: (10.0, False), 2: (10.0, False)}}
    dynamic = {"t_1": {1: (10.0, True), 2: (10.0, False)}}
    both = {"full": full, "dynamic": dynamic}
    assert within_budget(both, ["full", "dynamic"], 100, draws=600, seed=2)["t_1"] == pytest.approx(
        0.5, abs=0.07
    )
    with pytest.raises(ValueError, match="too few"):
        within_budget(both, ["full", "dynamic", "full"], 100, draws=5, seed=2)
