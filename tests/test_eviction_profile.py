import pytest

from comet.eviction_profile import (
    export_fields,
    held_share,
    reference_profile,
    reference_selections,
    target_of,
)

BUDGET = 4096


def event(logical, before, target, **tags):
    return {"logical_cached_tokens": logical, "physical_before": before, "target_tokens": target,
            **tags}


def fired(logical, before, target, count):
    return event(logical, before, target, turn_generated_tokens=count)


def call(prompt, generated):
    return {"prompt_tokens": prompt, "generated_tokens": generated}


def test_targets_are_a_budget_or_a_share_of_the_transcript():
    assert [target_of(BUDGET, None)(n) for n in (0, 4096, 9000)] == [0, 4096, 4096]
    assert [target_of(None, 0.5)(n) for n in (727, 728)] == [364, 364]
    assert target_of(BUDGET, 0.5)(9000) == BUDGET
    with pytest.raises(ValueError, match="retention"):
        target_of(None, None)


def test_held_share_is_one_until_a_selection_and_the_kept_entries_plus_new_tokens_after():
    assert held_share([], 100) == 1.0
    assert held_share([], 0) is None
    # Tokens 101 to 200 attend to 50 kept entries plus the tokens since the selection.
    expected = (100 + sum((50 + k) / (100 + k) for k in range(1, 101))) / 200
    assert held_share([event(100, 100, 50)], 200) == pytest.approx(expected)
    assert held_share([event(100, 100, 50)], 100) == 1.0
    # A budget held at every token: 4 entries kept once the transcript passes them.
    events = [event(n, 5, 4) for n in range(5, 9)]
    assert held_share(events, 8) == pytest.approx((4 + 5 / 5 + 5 / 6 + 5 / 7 + 5 / 8) / 8)


def test_held_share_refuses_events_that_are_not_one_continuous_cache():
    with pytest.raises(ValueError, match="continuous"):
        held_share([event(100, 100, 50), event(300, 300, 150)], 400)  # a rebuild refilled it
    with pytest.raises(ValueError, match="out of order"):
        held_share([event(100, 100, 50), event(90, 40, 20)], 400)
    with pytest.raises(ValueError, match="beyond"):
        held_share([event(100, 100, 50)], 60)


# Two calls over a 4,096-entry budget, worked by hand. Call 1 reads 5,000 tokens and cuts
# before its 128th generated token is forwarded. Call 2 starts at 5,130 tokens holding 4,099.
CALLS = [call(5000, 130), call(100, 260)]
EVENTS = [fired(5127, 5127, BUDGET, 128), fired(5357, 4326, BUDGET, 128), fired(5485, 4224, BUDGET, 256)]


def test_reference_selections_follow_the_trigger_over_the_recorded_calls():
    budget = target_of(BUDGET, None)
    assert reference_selections(CALLS, budget) == list(zip([1, 2, 2], EVENTS, strict=True))
    # A firing under the budget cuts nothing; a call under the interval never fires.
    assert reference_selections([call(3000, 130), call(500, 127)], budget) == []
    assert reference_selections([call(3000, 130), call(1200, 127), call(0, 128)], budget) == [
        (3, fired(4584, 4584, BUDGET, 128))
    ]
    assert reference_selections([call(600, 130)], target_of(None, 0.5)) == [
        (1, fired(727, 727, 364, 128))
    ]


def test_reference_profile_accepts_only_the_selections_the_calls_make():
    budget = target_of(BUDGET, None)
    assert reference_profile(CALLS, EVENTS, budget) == {
        "calls": 2, "calls_reaching_interval": 2, "firings": 3, "selections": 3,
        "first_selection_call": 1,
    }
    quiet = reference_profile([call(3000, 130), call(500, 127)], [], budget)
    assert (quiet["firings"], quiet["selections"], quiet["first_selection_call"]) == (1, 0, None)
    late = reference_profile([call(3000, 130), call(1200, 127), call(0, 128)],
                             [fired(4584, 4584, BUDGET, 128)], budget)
    assert late["first_selection_call"] == 3
    moved = [fired(5128, 5128, BUDGET, 128), *EVENTS[1:]]  # cut after the token was forwarded
    untagged = [event(5127, 5127, BUDGET), *EVENTS[1:]]
    for events in (EVENTS[:2], EVENTS[1:], moved, untagged, [*EVENTS, EVENTS[-1]]):
        with pytest.raises(ValueError, match="not those"):
            reference_profile(CALLS, events, budget)
    with pytest.raises(ValueError, match="not those"):
        reference_profile(CALLS, EVENTS, target_of(None, 0.5))


def test_a_failed_last_call_may_have_stopped_before_its_selection():
    budget = target_of(BUDGET, None)
    calls = [call(5000, 128)]
    assert reference_profile(calls, EVENTS[:1], budget, failed=True)["selections"] == 1
    assert reference_profile(calls, [], budget, failed=True)["selections"] == 0
    with pytest.raises(ValueError, match="not those"):
        reference_profile(calls, [], budget)
    with pytest.raises(ValueError, match="not those"):
        reference_profile([call(5000, 129)], [], budget, failed=True)


def test_export_fields_summarize_what_an_attempt_held():
    record = {"eviction_schedule": "reference", "entry_budget": BUDGET, "rebuilds": 0}
    trajectory = {"retention_events": EVENTS, "generation_calls": CALLS, "raw_token_ids": [0] * 5490}
    fields = export_fields(record, trajectory)
    assert fields["compactions"] == 3 and fields["generation_calls"] == CALLS
    assert fields["reference_profile"]["first_selection_call"] == 1
    assert fields["held_share"] == pytest.approx(held_share(EVENTS, 5490))
    assert 0.9 < fields["held_share"] < 1
    plain = export_fields({"rebuilds": 0}, {"retention_events": [], "raw_token_ids": [0] * 10})
    assert plain == {"compactions": 0, "held_share": 1.0}
    rebuilt = {"retention_events": [event(100, 100, 50), event(300, 300, 150)], "raw_token_ids": [0] * 400}
    assert export_fields({"rebuilds": 1}, rebuilt) == {"compactions": 2, "held_share": None}
    with pytest.raises(ValueError, match="not those"):
        export_fields(record, {**trajectory, "retention_events": EVENTS[:2]})
    with pytest.raises(ValueError, match="retention"):
        export_fields({"eviction_schedule": "reference"}, trajectory)


S, E, N = 1, 2, 3  # turn start, end of turn, newline


def transcript():
    """System and user turns, a generated turn, a tool response, then a turn cut off mid-way."""
    first = [S, 10, N, 20, 20, E, N, S, 11, N, 30, 30, 30, E, N, S, 12, N]
    block = [N, S, 11, N, 31, E, N, S, 12, N]
    return first + [40, 41, E] + block + [42, 43, 44, 45], [len(first), len(first) + 3 + len(block)]


def test_generation_calls_are_read_from_the_transcript_and_the_recorded_contexts():
    from comet.eviction_profile import generation_calls

    raw, contexts = transcript()
    limits = {"end_token": E, "max_new_tokens": 100, "max_context_tokens": 1000}
    assert generation_calls(raw, contexts, **limits) == [call(18, 3), call(10, 4)]
    # A turn that stops at its token limit generates no end token; the next block supplies it.
    capped = raw[:18] + [40, 41] + [E, N, S, 11, N, 31, E, N, S, 12, N] + [42, E]
    assert generation_calls(capped, [18, 31], **{**limits, "max_new_tokens": 2}) == [
        call(18, 2), call(11, 2)
    ]
    assert generation_calls(raw, contexts, **{**limits, "max_context_tokens": 33}) == [
        call(18, 3), call(10, 2)
    ]
    # A call that failed while its block was read generated nothing.
    assert generation_calls(raw[:25], contexts, **limits) == [call(18, 3), call(4, 0)]
    assert generation_calls([], [], **limits) == []
    counted = generation_calls(raw, contexts, **limits)
    assert sum(c["prompt_tokens"] + c["generated_tokens"] for c in counted) == len(raw)
    with pytest.raises(ValueError, match="contexts"):
        generation_calls(raw, [18, 20], **limits)
    with pytest.raises(ValueError, match="contexts"):
        generation_calls(raw, [18, 60, 70], **limits)
    assert generation_calls(raw, [18, 31, 60], **limits)[-1] == call(0, 0)
