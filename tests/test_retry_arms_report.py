import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("report_retry_arms", SCRIPTS / "report_retry_arms.py")
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)

RENTED, CORE, RETRY = "a6000r-dev38-retry-arms-v1", "a6000-dev19-core-v1", "a6000-dev19-retry-v1"
SAME, REFERENCE = "a6000-dev38-retry-v1", "a6000-dev38-recovery-v1"
NEW_SEEDS, OLD_SEEDS = (37, 41, 43, 47, 53), (17, 29, 31)
ONCE = {arm: condition for condition, arm in report.ONCE.items()}
FIRST = {arm: condition for condition, arm in report.FIRST.items()}
CLUSTER_TASKS, RENTED_TASKS, SIZES = ["a_1", "b_1"], ["a_2", "b_2"], (2, 2)
SUCCESS, FAIL = (
    'apis.supervisor.complete_task(status="success")',
    'apis.supervisor.complete_task(status="fail")',
)


def cell(
    condition, task, seed, passed, *, seconds=10.0, tokens=100, action=SUCCESS, status="completed"
):
    attempt = {
        "success": passed,
        "status": status,
        "elapsed_seconds": seconds,
        "decode_tokens": tokens,
        "decode_seconds": seconds / 2,
        "peak_kv_bytes": 2**20,
        "turns": [{"action": action}],
    }
    return {"task_id": task, "seed": seed, "condition": {"id": condition}, "attempts": [attempt]}


def block(names, tasks, seeds, passing, **fields):
    """Cells of every arm; `passing` maps an arm to the (task, seed) pairs that pass."""
    return [
        cell(names[arm], task, seed, (task, seed) in passing.get(arm, ()), **fields)
        for arm in report.ARMS
        for task in tasks
        for seed in seeds
    ]


def exports(rented=None, cluster=None):
    rented = rented or {}
    cluster = cluster or {}
    both = [
        c
        for c in block(ONCE, RENTED_TASKS, NEW_SEEDS, cluster)
        if c["condition"]["id"] in report.CLUSTER_38_SAME_SEEDS[SAME]
    ]
    return {
        RENTED: block(ONCE, RENTED_TASKS, NEW_SEEDS, rented),
        CORE: block(FIRST, CLUSTER_TASKS, OLD_SEEDS, cluster),
        RETRY: block(ONCE, CLUSTER_TASKS, NEW_SEEDS, cluster),
        SAME: both,
        REFERENCE: block(FIRST, RENTED_TASKS, OLD_SEEDS, cluster),
    }


def rows(record):
    return {row["id"]: row for row in record["declared"]}


def test_each_comparison_is_rebuilt_attempts_minus_twice_as_many_never_rebuild_attempts():
    passing = {
        "fixed": {("a_2", 37), ("a_2", 41)} | {("b_2", seed) for seed in NEW_SEEDS},
        "never": {("a_2", 37)},
    }
    declared = rows(report.build_record(exports(rented=passing), SIZES))
    # a_2: fixed passes 2 of 5 seeds and never 1 of 5; b_2: fixed always, never never.
    # The two cluster tasks pass nothing, so they add zero to each mean over four tasks.
    assert declared["R1"]["difference"] == pytest.approx((0.4 - 0.4 + 1.0) / 4)
    assert declared["R2"]["difference"] == pytest.approx((0.7 - 0.8 + 1.0) / 4)
    assert declared["R3"]["difference"] == pytest.approx((0.0 - 0.4 + 0.0) / 4)
    assert [row["expected_sign"] for row in declared.values()] == [1, 1, 1, 1]
    assert declared["R1"]["tasks"] == 4


def test_a_task_is_compared_with_attempts_of_one_machine_type_only():
    rented = {"fixed": {("a_2", 37)}}
    plain = report.build_record(exports(rented=rented), SIZES)
    cluster = {
        arm: {(task, seed) for task in RENTED_TASKS for seed in OLD_SEEDS + NEW_SEEDS}
        for arm in report.ARMS
    }
    shifted = report.build_record(exports(rented=rented, cluster=cluster), SIZES)
    # Cluster attempts on the rented host's tasks change the host comparison, not R1 to R4.
    assert [r["difference"] for r in plain["declared"]] == [
        r["difference"] for r in shifted["declared"]
    ]
    assert plain["host_comparison"] != shifted["host_comparison"]


def test_a_missing_cell_or_a_wrong_task_count_is_an_error_not_a_smaller_comparison():
    short = exports()
    short[RENTED] = short[RENTED][1:]
    with pytest.raises(ValueError):
        report.build_record(short, SIZES)
    with pytest.raises(ValueError):
        report.build_record(exports(), (2, 3))


def test_the_holm_adjustment_counts_the_four_declared_comparisons():
    passing = {"fixed": {(task, seed) for task in RENTED_TASKS for seed in NEW_SEEDS}}
    declared = report.build_record(exports(rented=passing), SIZES)["declared"]
    smallest = min(declared, key=lambda row: row["family_p"])
    assert smallest["holm_p"] == pytest.approx(min(1.0, 4 * smallest["family_p"]))
    assert all({"supported", "supported_after_holm"} <= set(row) for row in declared)


def test_the_host_comparison_pairs_the_repeated_arms_at_the_same_seeds():
    rented = {"full": {("a_2", 37), ("b_2", 37)}}
    cluster = {"full": {("a_2", 37)}}
    data = exports(rented=rented, cluster=cluster)
    for c in data[RENTED]:
        c["attempts"][0]["decode_seconds"] = 2.5
    host = report.build_record(data, SIZES)["host_comparison"]
    assert set(host) == {"full", "dynamic"}
    full = host["full"]
    assert (full["rented_passing"], full["cluster_passing"], full["attempts"]) == (2, 1, 10)
    assert full["cells_that_differ"] == 1
    assert full["rented_minus_cluster"]["difference"] == pytest.approx(0.1)
    # 100 tokens in 2.5 s on the rented host against 100 in 5 s on the cluster.
    assert (full["rented_decode_tokens_per_second"], full["cluster_decode_tokens_per_second"]) == (
        40.0,
        20.0,
    )


def test_four_against_eight_needs_eight_attempts_and_says_which_tasks_mix_hosts():
    tier = report.build_record(exports(), SIZES)["four_against_eight"]
    assert set(tier) == {"dev19_cluster", "dev57_mixed_hosts"}
    assert tier["dev19_cluster"]["fixed_minus_never"]["tasks"] == 2
    assert tier["dev57_mixed_hosts"]["fixed_minus_never"]["tasks"] == 4
    assert tier["dev57_mixed_hosts"]["tasks_mixing_hosts"] == 2


def test_the_subsets_repeat_the_comparisons_without_adjudication():
    subsets = report.build_record(exports(), SIZES)["subsets"]
    assert set(subsets) == {"dev19_cluster", "dev38_rented"}
    for scope in subsets.values():
        assert [row["id"] for row in scope] == ["R1", "R2", "R3", "R4"]
        assert not any({"holm_p", "supported_after_holm"} & set(row) for row in scope)


def test_exports_without_memory_or_decode_fields_still_give_the_declared_comparisons():
    data = exports(rented={"fixed": {("a_2", 37)}})
    for label in (CORE, RETRY, REFERENCE):
        for c in data[label]:
            for field in ("peak_kv_bytes", "decode_tokens", "decode_seconds"):
                del c["attempts"][0][field]
    record = report.build_record(data, SIZES)
    assert rows(record)["R1"]["difference"] == pytest.approx(0.2 / 4)
    old, new = record["costs"]["dev19_cluster"]["full"], record["costs"]["dev38_rented"]["full"]
    assert (old["mean_peak_kv_bytes"], old["attempts_with_peak_kv"]) == (None, 0)
    assert (new["mean_peak_kv_bytes"], new["attempts_with_peak_kv"]) == (2**20, 10)


def test_the_self_report_selector_keeps_the_first_reported_success_else_the_last_attempt():
    cells = [
        cell("full_once", "a_2", 37, False, action=FAIL),
        cell("full_once", "a_2", 41, True),
        cell("full_once", "a_2", 43, False),
        cell("full_once", "b_2", 37, False, action=FAIL),
        cell("full_once", "b_2", 41, True, status="timeout"),
        cell("full_once", "b_2", 43, False, action=FAIL),
    ]
    curve = report.self_report_curve(report.first_attempts(cells, {"full_once": "full"}), 3)["full"]
    # a_2: the first attempt reports failure, the second reports success and passes.
    # b_2: no attempt both completes and reports success, so the last one so far is kept:
    # the timed-out second attempt, which happens to pass, then the failing third.
    assert curve == {1: 0.0, 2: 1.0, 3: 0.5}


def test_the_cluster_tasks_use_their_eight_cluster_attempts():
    cluster = {
        "fixed": {("a_1", 17), ("a_1", 37)},
        "never": {("a_1", 29)},
        "dynamic": {("a_1", 17), ("a_1", 29), ("a_1", 37), ("a_1", 41)},
    }
    declared = rows(report.build_record(exports(cluster=cluster), SIZES))
    # a_1 over eight seeds: fixed passes 2, never 1, dynamic 4. Best of k of n passing seeds
    # is 1 - C(8 - n, k) / C(8, k). The other three tasks pass nothing.
    assert declared["R1"]["difference"] == pytest.approx((2 / 8 - 7 / 28) / 4)
    assert declared["R2"]["difference"] == pytest.approx((13 / 28 - 1 / 2) / 4)
    assert declared["R3"]["difference"] == pytest.approx((4 / 8 - 7 / 28) / 4)
    assert declared["R4"]["difference"] == pytest.approx((22 / 28 - 1 / 2) / 4)


def test_a_task_on_both_hosts_is_an_error():
    data = exports()
    data[RENTED] = data[RENTED] + block(ONCE, ["a_1"], NEW_SEEDS, {})
    with pytest.raises(ValueError, match="two hosts"):
        report.build_record(data, (2, 3))


def test_an_incomplete_host_comparison_is_an_error():
    data = exports()
    data[SAME] = data[SAME][1:]
    with pytest.raises(ValueError):
        report.build_record(data, SIZES)


def test_an_attempt_without_a_last_action_does_not_report_success():
    attempt = cell("full_once", "a_2", 37, True)["attempts"][0]
    attempt["turns"] = [{"action": None}]
    assert report.reported_success(attempt) is False
    attempt["turns"] = []
    assert report.reported_success(attempt) is False
