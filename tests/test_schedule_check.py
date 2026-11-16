import json

from comet.schedule_check import check, violations


def event(logical, before, target, deferred=None):
    row = {"logical_cached_tokens": logical, "physical_before": before, "target_tokens": target}
    return row if deferred is None else {**row, "deferred_tokens": deferred}


def attempt(schedule=None, status="completed", logical=400, physical=200, target=200, **extra):
    metrics = {"logical_cached_tokens": logical, "physical_cached_tokens": physical,
               "retention_target_tokens": target}
    record = {"status": status, "metrics": metrics, **extra}
    return record if schedule is None else {**record, "eviction_schedule": schedule}


FIRST = [event(300, 300, 150, 300), event(428, 278, 214), event(430, 216, 215)]
TURN = [event(300, 300, 150, 300), event(302, 152, 151), event(398, 247, 199, 96)]


def test_attempts_that_follow_their_schedule_pass():
    assert violations(attempt(), {"retention_events": [event(128, 128, 64)]}) == []
    assert violations(attempt("first_turn"), {"retention_events": FIRST}) == []
    assert violations(attempt("turn"), {"retention_events": TURN}) == []
    # A timed-out attempt may stop mid-block above its target; only its events are checked.
    late = attempt("turn", status="timeout", physical=350)
    assert violations(late, {"retention_events": TURN}) == []
    rebuilt = [*TURN, event(900, 900, 450)]
    assert violations(attempt("turn", rebuilds=1), {"retention_events": rebuilt}) == []


def test_each_declared_gate_is_caught():
    tagged = {"retention_events": [event(128, 128, 64, 128)]}
    assert violations(attempt(), tagged) == ["an unscheduled attempt recorded a deferred compaction"]
    chunked = {"retention_events": [event(128, 128, 64), event(256, 192, 128)]}
    assert "whole first turn" in violations(attempt("first_turn"), chunked)[0]
    partial = {"retention_events": [event(300, 280, 150, 300)]}
    assert "whole first turn" in violations(attempt("first_turn"), partial)[0]
    twice = {"retention_events": [*FIRST, event(600, 385, 300, 170)]}
    assert violations(attempt("first_turn"), twice) == ["a block after the first turn was deferred"]
    assert violations(attempt("turn"), chunked) == ["a block was compacted before all of it was read"]
    assert violations(attempt("turn"), {"retention_events": []}) == [
        "a completed scheduled attempt recorded no compaction"
    ]
    over = attempt("turn", physical=201)
    assert violations(over, {"retention_events": TURN}) == ["the attempt did not end holding its target"]
    off = attempt("turn", logical=500)
    assert violations(off, {"retention_events": TURN}) == [
        "the final target is not the configured share of the transcript"
    ]


def save(root, name, record, events):
    directory = root / name
    directory.mkdir(parents=True)
    (directory / "attempt.json").write_text(json.dumps(record))
    (directory / "trajectory.json").write_text(json.dumps({"retention_events": events}))


def test_a_run_passes_only_with_every_expected_schedule_and_no_violation(tmp_path):
    assert not check(tmp_path, ("chunk",))["passed"]
    save(tmp_path, "cell-a/attempt-0", attempt(), [event(128, 128, 64)])
    save(tmp_path, "cell-b/attempt-0", attempt("first_turn"), FIRST)
    result = check(tmp_path, ("chunk", "first_turn", "turn"))
    assert not result["passed"] and result["schedules_without_attempts"] == ["turn"]
    save(tmp_path, "cell-c/attempt-0", attempt("turn"), TURN)
    result = check(tmp_path, ("chunk", "first_turn", "turn"))
    assert result["passed"] and result["by_schedule"] == {"chunk": 1, "first_turn": 1, "turn": 1}
    save(tmp_path, "cell-c/attempt-1", attempt("turn", physical=260), TURN)
    result = check(tmp_path, ("chunk", "first_turn", "turn"))
    assert not result["passed"] and result["rows"][-1]["violations"]
