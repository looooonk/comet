import importlib.util
import json
import sys
from pathlib import Path

import pytest

from comet.config import Experiment

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "scripts"
CONFIGS = REPO / "configs" / "qwen9b" / "a100" / "cap-confirmation"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location(
    "report_a100_cap_confirmation", SCRIPTS / "report_a100_cap_confirmation.py"
)
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)

TASKS = ["a_1", "a_2", "b_1", "b_2", "c_1", "c_2"]
# Enough families for both intervals to exclude zero when every task differs.
MANY = [f"f{family}_{variant}" for family in range(15) for variant in (1, 2)]
ADJUDICATED = {"holm_p", "supported", "supported_after_holm"}


def cells(budget, recovery, solved, tasks=TASKS, first=()):
    return [
        {
            "task_id": task,
            "seed": 17,
            "condition": {"id": f"agentkv_b{budget}_turn_{recovery}"},
            "oracle_success": task in solved,
            "single_attempt_success": task in first,
            "attempts": [
                {
                    "status": "completed",
                    "success": task in solved,
                    "elapsed_seconds": 10.0,
                    "generated_tokens": 100,
                    "turns": [],
                }
            ],
        }
        for task in tasks
    ]


def pair(budget, baseline, kept, tasks=TASKS):
    return {
        report.RUNS[budget]: cells(budget, "never", baseline, tasks)
        + cells(budget, report.KEPT, kept, tasks)
    }


def exports(with_2048=True):
    runs = pair(1024, {"a_1"}, {"a_1", "a_2", "b_1", "c_1"})
    if with_2048:
        runs.update(pair(2048, {"a_1", "b_1"}, {"a_1", "b_1", "c_2"}))
    return runs


def test_each_comparison_is_the_kept_policy_minus_the_baseline_at_one_budget():
    k1, k2 = report.declared(exports(), TASKS, "oracle_success")
    assert (k1["id"], k1["expected_sign"], k2["id"], k2["expected_sign"]) == ("K1", 1, "K2", 0)
    assert (k1["left"], k1["right"]) == (pytest.approx(4 / 6), pytest.approx(1 / 6))
    assert k1["difference"] == pytest.approx(3 / 6)
    assert k2["difference"] == pytest.approx(1 / 6)


def test_the_arms_are_the_conditions_of_the_committed_configurations():
    for budget, run in report.RUNS.items():
        config = json.loads((CONFIGS / f"b{budget}-seed17.json").read_text())
        recovery = {condition["id"]: condition["recovery"] for condition in config["conditions"]}
        looked_up = {
            condition
            for sources in report.ARMS.values()
            for label, condition in sources
            if label == run
        }
        assert looked_up == set(recovery)
        assert recovery[report.ARMS[f"kept_{budget}"][0][1]] == report.KEPT
        assert recovery[report.ARMS[f"baseline_{budget}"][0][1]] == "never"


def test_the_scopes_are_the_57_tasks_of_both_runs_split_into_19_and_38():
    scopes = report.scopes()
    assert scopes["dev57"] == scopes["dev19"] + scopes["dev38"]
    sizes = (len(scopes["dev19"]), len(scopes["dev38"]), len(set(scopes["dev57"])))
    assert sizes == (19, 38, 57)
    for budget in report.RUNS:
        run = Experiment.load(CONFIGS / f"b{budget}-seed17.json")
        assert set(run.task_ids) == set(scopes["dev57"])


def test_the_holm_adjustment_counts_a_comparison_that_did_not_run():
    k1, k2 = report.declared(exports(with_2048=False), TASKS, "oracle_success")
    assert k1["holm_p"] == pytest.approx(min(1.0, 2 * k1["family_p"]))
    assert k2["unavailable"] == "kept_2048" and "difference" not in k2

    k1, k2 = report.declared(pair(2048, {"a_1"}, set(TASKS)), TASKS, "oracle_success")
    assert k1["unavailable"] == "kept_1024" and not ADJUDICATED & set(k1)
    assert k2["holm_p"] == pytest.approx(min(1.0, 2 * k2["family_p"]))


def test_an_arm_that_misses_a_task_is_unavailable_not_compared():
    runs = exports()
    runs[report.RUNS[2048]] = cells(2048, "never", set(), TASKS[:5]) + cells(
        2048, report.KEPT, set()
    )
    _, k2 = report.declared(runs, TASKS, "oracle_success")
    assert k2["unavailable"] == "baseline_2048"


def test_k1_is_supported_only_as_a_gain_and_k2_in_either_direction():
    everything, nothing = set(MANY), set()
    gain, _ = report.declared(pair(1024, nothing, everything, MANY), MANY, "oracle_success")
    loss, _ = report.declared(pair(1024, everything, nothing, MANY), MANY, "oracle_success")
    assert gain["difference"] == 1 and gain["supported_after_holm"] is True
    assert loss["difference"] == -1 and loss["supported_after_holm"] is False

    _, k2 = report.declared(pair(2048, everything, nothing, MANY), MANY, "oracle_success")
    assert k2["difference"] == -1 and k2["supported_after_holm"] is True


def test_first_attempt_success_is_read_from_its_own_field():
    runs = {
        report.RUNS[1024]: cells(1024, "never", set(TASKS), first={"a_1"})
        + cells(1024, report.KEPT, set(TASKS), first={"a_1", "b_1", "c_1"})
    }
    assert report.declared(runs, TASKS, "oracle_success")[0]["difference"] == 0
    first = report.declared(runs, TASKS, "single_attempt_success")[0]
    assert first["difference"] == pytest.approx(2 / 6)


def test_the_budget_interaction_is_the_gain_at_1024_minus_the_gain_at_2048():
    row = report.budget_interaction(exports(), TASKS)
    assert row["difference"] == pytest.approx(3 / 6 - 1 / 6)
    assert report.budget_interaction(exports(with_2048=False), TASKS) == {
        "unavailable": "kept_2048"
    }


def test_the_record_adjudicates_only_the_declared_scope_and_marks_an_incomplete_arm():
    runs = exports()
    runs[report.RUNS[2048]] = cells(2048, "never", set(), TASKS[:5]) + cells(
        2048, report.KEPT, set()
    )
    record = report.build_record(runs, {"dev57": TASKS, "dev19": TASKS[:4]})

    k1, k2 = record["declared_oracle"]
    assert k1["holm_p"] == pytest.approx(min(1.0, 2 * k1["family_p"]))
    assert k2["unavailable"] == "baseline_2048"

    whole, subset = record["descriptive"]["dev57"], record["descriptive"]["dev19"]
    assert set(whole["arms"]) == set(subset["arms"]) == set(report.ARMS)
    assert whole["arms"]["baseline_2048"] == {"unavailable": True}
    assert whole["arms"]["kept_1024"]["oracle_cells"] == 4
    # The 2,048 baseline lacks only the sixth task, so it is complete on the first four.
    assert subset["arms"]["baseline_2048"]["cells"] == 4
    for scope in (whole, subset):
        for key in (
            "declared_comparisons_oracle_unadjusted",
            "declared_comparisons_first_attempt_unadjusted",
        ):
            assert [row["id"] for row in scope[key]] == ["K1", "K2"]
            assert not any(ADJUDICATED & set(row) for row in scope[key])
    assert whole["gain_at_1024_minus_gain_at_2048"] == {"unavailable": "baseline_2048"}
