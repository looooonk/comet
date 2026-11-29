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



BUDGET = 4096


def fired(logical, before, target, generated):
    return {**event(logical, before, target), "turn_generated_tokens": generated}


def call(prompt, generated):
    return {"prompt_tokens": prompt, "generated_tokens": generated}


def published(calls, events, schedule="reference", **options):
    record = {**attempt(schedule, **options), "entry_budget": BUDGET}
    return record, {"retention_events": events, "generation_calls": calls}


# Worked by hand: call 1 reads 5,000 tokens and cuts before its 128th generated token is
# forwarded; call 2 starts at 5,130 tokens holding 4,099 entries and cuts at 128 and 256.
CALLS = [call(5000, 130), call(100, 260)]
CUTS = [fired(5127, 5127, BUDGET, 128), fired(5357, 4326, BUDGET, 128), fired(5485, 4224, BUDGET, 256)]


def test_reference_attempts_pass_when_they_record_exactly_the_trigger_s_selections():
    assert violations(*published(CALLS, CUTS)) == []
    # A firing under the budget cuts nothing, and a call under the interval never fires.
    assert violations(*published([call(3000, 130), call(500, 127)], [])) == []
    # The cache exceeds its target between selections, so the final count is not a gate.
    assert violations(*published(CALLS[:1], CUTS[:1], physical=4099, logical=5130)) == []
    plain = attempt("reference"), {"retention_events": [fired(727, 727, 364, 128)],
                                   "generation_calls": [call(600, 130)]}
    assert violations(*plain) == []


def test_each_reference_gate_is_caught():
    wrong = ["recorded selections are not those the reference schedule makes"]
    assert violations(*published(CALLS, CUTS[:2])) == wrong  # the last firing was skipped
    assert violations(*published(CALLS, CUTS[1:])) == wrong
    assert violations(*published([call(3000, 100), call(500, 60)], CUTS[:1])) == wrong
    moved = [fired(5128, 5128, BUDGET, 128), *CUTS[1:]]  # cut after the token was forwarded
    assert violations(*published(CALLS, moved)) == wrong
    assert violations(*published(CALLS, [event(5127, 5127, BUDGET), *CUTS[1:]])) == [
        "a selection ran outside the decode trigger"
    ]
    record, trajectory = published(CALLS, CUTS)
    del trajectory["generation_calls"]
    assert violations(record, trajectory) == ["the trajectory does not record its generation calls"]
    halved = [fired(5127, 5127, 2564, 128)]
    assert violations(*published(CALLS[:1], halved)) == [
        "a selection did not end at the entry budget", *wrong
    ]
    # Without a budget the target is the configured share of the transcript.
    plain = attempt("reference"), {"retention_events": [fired(727, 727, 300, 128)],
                                   "generation_calls": [call(600, 130)]}
    assert violations(*plain) == wrong
    leaked = {"retention_events": [fired(128, 128, 64, 128)]}
    assert violations(attempt(), leaked) == [
        "an attempt outside the reference schedule recorded a decode-trigger selection"
    ]


def test_a_call_that_failed_on_its_interval_token_may_lack_its_selection():
    record, trajectory = published([call(5000, 128)], [], status="timeout")
    assert violations(record, trajectory) == [
        "recorded selections are not those the reference schedule makes"
    ]
    record["generation_failures"] = [{"generated_tokens": 128}]
    assert violations(record, trajectory) == []
    assert violations(record, {**trajectory, "retention_events": CUTS[:1]}) == []
    late = {**trajectory, "generation_calls": [call(5000, 129)]}
    assert violations(record, late) == [
        "recorded selections are not those the reference schedule makes"
    ]


def test_a_budget_held_every_turn_ends_at_the_budget_or_the_whole_transcript():
    held = [event(4500, 4500, BUDGET, 800), event(4501, BUDGET + 1, BUDGET)]
    full = {"logical": 9000, "physical": BUDGET, "target": BUDGET}
    assert violations(*published([], held, "turn", **full)) == []
    short = {"logical": 3000, "physical": 3000, "target": 3000}
    assert violations(*published([], [], "turn", **short)) == []
    assert violations(*published([], [], "turn", **full)) == [
        "a completed scheduled attempt recorded no compaction"
    ]
    assert violations(*published([], held, "turn", logical=9000, physical=4500, target=4500)) == [
        "the final target is not the entry budget"
    ]
    assert violations(*published([], held, "turn", logical=9000, physical=4200, target=BUDGET)) == [
        "the attempt did not end holding its target"
    ]
    assert violations(*published([], [event(4500, 4500, 2250, 800)], "turn", **full)) == [
        "a selection did not end at the entry budget"
    ]
    # An attempt that did not complete has no final counts to read.
    cut = {**attempt("turn", status="timeout"), "entry_budget": BUDGET, "metrics": {}}
    assert violations(cut, {"retention_events": []}) == []


def test_a_reference_run_passes_only_when_the_trigger_cut_the_cache_somewhere(tmp_path):
    def keep(name, record, trajectory):
        save(tmp_path, name, record, trajectory["retention_events"])
        (tmp_path / name / "trajectory.json").write_text(json.dumps(trajectory))

    keep("cell-b/attempt-0", *published([call(3000, 130)], []))
    quiet = check(tmp_path, ("reference",))
    assert not quiet["passed"] and quiet["reference_attempts_with_a_selection"] == 0
    assert not any(row["violations"] for row in quiet["rows"])
    keep("cell-b/attempt-1", *published(CALLS, CUTS))
    assert check(tmp_path, ("reference",))["passed"]
    # The unchanged arm must be there, and it names neither a schedule nor a budget.
    result = check(tmp_path, ("chunk", "reference"))
    assert not result["passed"] and result["schedules_without_attempts"] == ["chunk"]
    budgeted = {**attempt(), "entry_budget": BUDGET}
    save(tmp_path, "cell-a/attempt-0", budgeted, [])
    result = check(tmp_path, ("chunk", "reference"))
    assert not result["passed"] and result["unchanged_attempts"] == 0
    save(tmp_path, "cell-a/attempt-1", attempt(), [event(128, 128, 64)])
    result = check(tmp_path, ("chunk", "reference"))
    assert result["passed"] and result["unchanged_attempts"] == 1
    assert result["reference_attempts_with_a_selection"] == 1
    assert [row["entry_budget"] for row in result["rows"]] == [BUDGET, None, BUDGET, BUDGET]
