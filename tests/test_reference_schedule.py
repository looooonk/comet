"""The pinned engine's decode trigger and an absolute entry budget, in the hybrid backend."""

from dataclasses import replace
from types import SimpleNamespace

import pytest
from test_controls import BRANCH, NATIVE, Engine, Environment, arm, experiment, run, settings
from test_eviction_schedule import compactions, scheduled_engine, stub_engine

from comet._commands import engine_settings
from comet.artifacts import read_json
from comet.config import Experiment
from comet.engine import retention_target
from comet.engine.contracts import REFERENCE_COMPACT_INTERVAL
from comet.errors import BudgetExpired, UnsupportedPath

BUDGET = 200


def budgeted(identifier="budgeted", **flags):
    return arm(identifier, **{"retention": 1.0, "entry_budget": BUDGET, **flags})


def test_reference_interval_is_the_pinned_engine_default():
    assert REFERENCE_COMPACT_INTERVAL == 128


def test_options_round_trip_and_are_serialized_only_when_set():
    plain = experiment([arm()])
    reference = experiment([arm(eviction_schedule="reference")])
    held = experiment([budgeted(eviction_schedule="turn")])
    published = experiment([budgeted(eviction_schedule="reference")])
    assert len({plain.digest, reference.digest, held.digest, published.digest}) == 4
    assert "entry_budget" not in plain.to_dict()["conditions"][0]
    assert "entry_budget" not in reference.to_dict()["conditions"][0]
    condition = published.to_dict()["conditions"][0]
    assert (condition["entry_budget"], condition["retention"]) == (BUDGET, 1.0)
    assert condition["eviction_schedule"] == "reference"
    assert Experiment.from_dict(published.to_dict()).digest == published.digest


@pytest.mark.parametrize(
    "conditions,options",
    [
        ([arm(entry_budget=BUDGET)], {}),  # a budget replaces the fraction, so retention must be 1
        ([arm(retention=1.0)], {}),
        ([budgeted(entry_budget=True)], {}),
        ([budgeted(entry_budget=0)], {}),
        ([budgeted(entry_budget=-4)], {}),
        ([budgeted(entry_budget=199.5)], {}),
        ([budgeted(entry_budget="200")], {}),
        ([budgeted(entry_budget=23)], {}),  # below AgentKV's 24 mandatory entries
        ([budgeted(entry_budget=4096)], {}),  # the fixture's context limit: it could never bind
        ([budgeted(method="full")], {}),
        ([budgeted(protect_prompt=True)], {}),
        ([budgeted(prompt_outside_budget=True)], {}),
        ([budgeted()], {"changes": {"engine": NATIVE}}),
        ([budgeted()], {"changes": BRANCH}),
        ([arm(method="full", retention=1.0, eviction_schedule="reference")], {}),
        ([arm(eviction_schedule="reference")], {"changes": {"engine": NATIVE}}),
        ([arm(eviction_schedule="reference")], {"changes": BRANCH}),
        ([arm(eviction_schedule="reference", recovery="fixed")], {}),
        ([arm(eviction_schedule="reference", recovery="dynamic")], {}),
        ([budgeted(eviction_schedule="reference", recovery="symptom")], {"symptom_markers": ["x"]}),
    ],
)
def test_options_are_rejected_where_they_are_undefined(conditions, options):
    with pytest.raises(ValueError):
        experiment(conditions, **options)


def test_a_budget_may_be_held_under_any_schedule_and_rebuilt_outside_the_reference_one():
    experiment([budgeted()])
    experiment([budgeted(eviction_schedule="first_turn")])
    experiment([budgeted(eviction_schedule="turn", recovery="fixed")])
    experiment([arm(eviction_schedule="reference", reminder=True)])


def test_entry_budget_replaces_the_fraction_in_the_target():
    for tokens, expected in ((0, 0), (150, 150), (200, 200), (201, 200), (9000, 200)):
        assert retention_target(tokens, 1, "agentkv", entry_budget=BUDGET) == expected
    assert retention_target(9000, 1, "rkv", entry_budget=8) == 8
    assert retention_target(9000, 1, "streamingllm", entry_budget=16) == 16
    for arguments, options in (
        ((100, 0.5, "agentkv"), {"entry_budget": BUDGET}),
        ((100, 1, "agentkv"), {"entry_budget": 23}),
        ((100, 1, "full"), {"entry_budget": BUDGET}),
        ((100, 1, "agentkv", 4), {"entry_budget": BUDGET}),
        ((100, 1, "agentkv", 0, 4), {"entry_budget": BUDGET}),
        ((100, 1, "agentkv"), {"entry_budget": -1}),
        ((100, 1, "agentkv"), {"entry_budget": True}),
        ((100, 1, "agentkv"), {"entry_budget": 200.0}),
        ((100, 1, "agentkv"), {}),
    ):
        with pytest.raises(ValueError):
            retention_target(*arguments, **options)


def test_options_are_part_of_the_policy_fingerprint_only_when_set():
    plain = settings()
    assert plain.fingerprint() == "02389d4e237065aa237b51634e775eb0479442b7511be6d7e46a07ec26e679e9"
    reference = settings(eviction_schedule="reference")
    held = settings(retention=1.0, entry_budget=BUDGET)
    published = settings(retention=1.0, entry_budget=BUDGET, eviction_schedule="reference")
    fingerprints = {s.fingerprint() for s in (plain, reference, held, published)}
    assert len(fingerprints) == 4
    assert settings(retention=1.0, entry_budget=300).fingerprint() != held.fingerprint()
    assert reference.fingerprint(policy=False) == plain.fingerprint(policy=False)
    assert published.fingerprint(policy=False) == plain.fingerprint(policy=False)
    for changes in (
        {"entry_budget": BUDGET},
        {"retention": 1.0},
        {"retention": 1.0, "entry_budget": 4},
        {"retention": 1.0, "entry_budget": 1024},  # the fixture's context limit
        {"method": "full", "retention": 1.0, "entry_budget": BUDGET},
        {"retention": 1.0, "entry_budget": BUDGET, "protected_prefix_tokens": 4},
        {"method": "full", "retention": 1.0, "eviction_schedule": "reference"},
    ):
        with pytest.raises(ValueError):
            settings(**changes)


def test_engine_settings_of_a_budgeted_condition_are_valid_before_the_policy_is_set(tmp_path):
    config = experiment([budgeted(eviction_schedule="reference"), arm("plain")])
    built = [engine_settings(config, c, tmp_path, integration_smoke=True) for c in config.conditions]
    assert [s.entry_budget for s in built] == [BUDGET, 0]
    assert [(s.method, s.retention, s.eviction_schedule) for s in built] == [
        ("agentkv", 1.0, "chunk"),
        ("agentkv", 0.5, "chunk"),
    ]


class Budgeting(Engine):
    supports_eviction_schedule = True
    supports_entry_budget = True


def test_runner_passes_and_records_the_options_only_when_set(tmp_path):
    config = experiment(
        [
            arm("plain"),
            budgeted("published", eviction_schedule="reference"),
            budgeted("held", eviction_schedule="turn"),
            arm("reference", eviction_schedule="reference"),
        ]
    )
    cells, engine = run(config, tmp_path, engine_type=Budgeting)
    assert engine.policies == [
        ("agentkv", 0.5, {}),
        ("agentkv", 1.0, {"eviction_schedule": "reference", "entry_budget": BUDGET}),
        ("agentkv", 1.0, {"eviction_schedule": "turn", "entry_budget": BUDGET}),
        ("agentkv", 0.5, {"eviction_schedule": "reference"}),
    ]
    plain, published, held, reference = (cell["attempts"][0] for cell in cells)
    assert "entry_budget" not in plain and "entry_budget" not in cells[0]["condition"]
    assert published["entry_budget"] == held["entry_budget"] == BUDGET
    assert published["eviction_schedule"] == reference["eviction_schedule"] == "reference"
    assert "entry_budget" not in reference
    assert all(a["status"] == "completed" for c in cells for a in c["attempts"])
    # Only the reference trigger depends on each call's length, so only it records the calls.
    for attempt, recorded in ((plain, False), (published, True), (held, False), (reference, True)):
        trajectory = read_json(tmp_path / attempt["artifact_dir"] / "trajectory.json")
        assert ("generation_calls" in trajectory) is recorded
        assert all(set(turn) == {"response", "action", "observation"} for turn in trajectory["turns"])
        if recorded:
            calls = trajectory["generation_calls"]
            assert [call["generated_tokens"] for call in calls] == [1] * 4
            tokens = sum(call["prompt_tokens"] + call["generated_tokens"] for call in calls)
            assert tokens == len(trajectory["raw_token_ids"])


def test_a_reference_call_is_recorded_when_its_turn_is_cut_off_or_it_fails(tmp_path):
    class Expiring(Environment):
        def execute(self, action, **kwargs):
            if self.count == 1:
                raise BudgetExpired("Budget expired during tool")
            return super().execute(action, **kwargs)

    config = experiment([budgeted(eviction_schedule="reference")])
    cells, _ = run(config, tmp_path / "tool", engine_type=Budgeting, environment_type=Expiring)
    attempt = cells[0]["attempts"][0]
    trajectory = read_json(tmp_path / "tool" / attempt["artifact_dir"] / "trajectory.json")
    assert attempt["status"] == "timeout" and len(trajectory["turns"]) == 1
    assert [call["generated_tokens"] for call in trajectory["generation_calls"]] == [1, 1]

    class Failing(Budgeting):
        def generate(self, tokens, **kwargs):
            if self.raw_token_ids:
                self.last_generation = {"prompt_tokens": len(tokens), "generated_tokens": 128}
                raise BudgetExpired("Budget expired during inference")
            return super().generate(tokens, **kwargs)

    cells, _ = run(config, tmp_path / "call", engine_type=Failing)
    attempt = cells[0]["attempts"][0]
    trajectory = read_json(tmp_path / "call" / attempt["artifact_dir"] / "trajectory.json")
    assert attempt["status"] == "timeout" and len(attempt["generation_failures"]) == 1
    assert [call["generated_tokens"] for call in trajectory["generation_calls"]] == [1, 128]


def test_runner_refuses_a_budget_the_engine_cannot_hold(tmp_path):
    class Scheduled(Engine):
        supports_eviction_schedule = True

    with pytest.raises(UnsupportedPath, match="entry budget"):
        run(experiment([budgeted()]), tmp_path / "plain")
    with pytest.raises(UnsupportedPath, match="entry budget"):
        run(experiment([budgeted(eviction_schedule="turn")]), tmp_path / "turn", engine_type=Scheduled)


def test_reference_schedule_selects_only_on_the_decode_trigger():
    engine = stub_engine("reference")
    engine.generate([0] * 300, 130, 0, 1.0, deadline=0)
    # Nothing while the block is read; the 128th token is sampled, then the cache before it is cut.
    assert engine.log[:3] == [("prefill", 128), ("prefill", 128), ("prefill", 44)]
    assert engine.log[3:131] == [("decode", 1)] * 127 + [("compact", 427)]
    assert engine.log[131:] == [("decode", 1)] * 3
    assert engine._events == [{"logical_cached_tokens": 427, "turn_generated_tokens": 128}]
    assert engine.last_generation["compaction_seconds"] == 0.25
    assert engine.last_generation["generated_tokens"] == 130


def test_reference_trigger_restarts_with_each_call_and_ignores_the_end_of_a_turn():
    engine = stub_engine("reference")
    engine.generate([0] * 300, 127, 0, 1.0, deadline=0)
    engine.generate([0] * 200, 127, 0, 1.0, deadline=0)
    assert compactions(engine) == []
    engine.generate([], 256, 0, 1.0, deadline=0)
    assert compactions(engine) == [754 + 127, 754 + 255]
    assert [event["turn_generated_tokens"] for event in engine._events] == [128, 256]
    assert all("deferred_tokens" not in event for event in engine._events)


def test_reference_trigger_fires_when_the_interval_token_ends_the_turn():
    engine = stub_engine("reference")
    engine.tokenizer = SimpleNamespace(eos_token_id=7)
    engine.generate([0] * 10, 5, 0, 1.0, deadline=0)
    assert compactions(engine) == [] and len(engine._raw) == 11
    samples = iter([3] * 127 + [7])
    engine._sample = lambda temperature, top_p: next(samples)
    result = engine.generate([0] * 10, 200, 0, 1.0, deadline=0)
    assert result.finished and result.generated_tokens == 128
    assert compactions(engine) == [21 + 127]


def published_engine(method, schedule):
    """Installed selectors under an entry budget, driven through the real generation loop."""
    engine = scheduled_engine(method, "chunk")
    engine.settings = replace(
        engine.settings, retention=1.0, entry_budget=BUDGET, eviction_schedule=schedule
    )
    engine._sample = lambda temperature, top_p: 0
    engine.tokenizer = SimpleNamespace(eos_token_id=-1)
    engine._next_logits, engine.memory_stats = object(), lambda: {}
    return engine


@pytest.mark.parametrize("method", ["agentkv", "rkv", "streamingllm"])
def test_published_arm_cuts_to_the_budget_only_when_the_trigger_fires(method):
    engine = published_engine(method, "reference")
    engine.generate([0] * 300, 100, 0, 1.0, deadline=0)
    assert engine.cache.get_seq_length() == 400 and engine._events == []
    engine.generate([0] * 50, 130, 0, 1.0, deadline=0)
    # 450 tokens read, 127 forwarded, the selection, then tokens 128 to 130.
    assert engine._events == [
        {
            "logical_cached_tokens": 577,
            "physical_before": 577,
            "target_tokens": BUDGET,
            "turn_generated_tokens": 128,
        }
    ]
    assert engine.cache.get_seq_length() == BUDGET + 3
    for index in engine.attention_layers:
        assert engine._positions[index].shape[1] == BUDGET + 3
        assert (engine._positions[index][:, 1:] > engine._positions[index][:, :-1]).all()
    engine.generate([0] * 100, 127, 0, 1.0, deadline=0)
    assert engine.cache.get_seq_length() == BUDGET + 230 and len(engine._events) == 1


def test_published_arm_never_selects_under_its_budget():
    engine = published_engine("agentkv", "reference")
    engine.generate([0] * 40, 130, 0, 1.0, deadline=0)
    assert engine.cache.get_seq_length() == 170 and engine._events == []
    engine.generate([0] * 10, 256, 0, 1.0, deadline=0)
    # 180 + 127 entries exceed the budget at the first firing; 128 more arrive before the second.
    assert [(e["physical_before"], e["turn_generated_tokens"]) for e in engine._events] == [
        (307, 128),
        (BUDGET + 128, 256),
    ]
    assert all(event["target_tokens"] == BUDGET for event in engine._events)


@pytest.mark.parametrize("method", ["agentkv", "rkv", "streamingllm"])
def test_budget_held_every_turn_meets_the_target_at_every_generated_token(method):
    engine = published_engine(method, "turn")
    progress = engine._progress()
    for block in (150, 100, 300, 40):
        before = len(engine._events)
        engine._read([0] * block, 0, progress)
        logical = len(engine._raw)
        expected = [block] if logical > BUDGET else []
        assert [e["deferred_tokens"] for e in engine._events[before:]] == expected
        for _ in range(5):
            assert engine.cache.get_seq_length() == min(len(engine._raw), BUDGET)
            engine._forward([0], 0, progress, prefill=False)
    assert all(
        event["target_tokens"] == min(event["logical_cached_tokens"], BUDGET)
        for event in engine._events
    )
    assert max(event["physical_before"] for event in engine._events) == BUDGET + 300
