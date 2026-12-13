import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location(
    "report_a100_schedule", SCRIPTS / "report_a100_schedule.py"
)
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)

TASKS = ["a_1", "a_2", "b_1", "b_2", "c_1", "c_2"]
PAIR17, REFS17 = report.RUNS[17]
PAIR29, _ = report.RUNS[29]


def cells(condition, seed, solved, tasks=TASKS):
    return [
        {
            "task_id": task,
            "seed": seed,
            "condition": {"id": condition},
            "oracle_success": task in solved,
            "single_attempt_success": False,
        }
        for task in tasks
    ]


def exports():
    return {
        PAIR17: cells("agentkv_50_never", 17, {"a_1"})
        + cells("agentkv_50_first_never", 17, set(TASKS)),
        # Seed 29 stopped early for the default schedule: only three of its tasks have a cell.
        PAIR29: cells("agentkv_50_never", 29, set(), TASKS[:3])
        + cells("agentkv_50_first_never", 29, set()),
    }


def test_a_comparison_uses_only_the_seeds_both_arms_completed():
    row = report.paired(exports(), "first_never", "never", "oracle_success", TASKS)
    assert row["seeds"] == [17]
    assert row["difference"] == pytest.approx(5 / 6)
    assert (row["left"], row["right"]) == (pytest.approx(1.0), pytest.approx(1 / 6))


def test_an_arm_without_a_complete_seed_is_named_not_compared():
    row = report.paired(exports(), "first_never", "full", "oracle_success", TASKS)
    assert row["unavailable"] == "full" and "difference" not in row


def test_the_holm_adjustment_counts_all_five_declared_comparisons():
    scopes = {"dev38": TASKS, "dev57": TASKS}
    rows = report.declared(exports(), scopes, "oracle_success")
    assert [row["id"] for row in rows] == ["R1", "R2", "R3", "R4", "R5"]
    ran = [row for row in rows if "difference" in row]
    assert [row["id"] for row in ran] == ["R1"]
    assert ran[0]["holm_p"] == pytest.approx(min(1.0, 5 * ran[0]["family_p"]))
    assert all("unavailable" in row for row in rows[1:])
