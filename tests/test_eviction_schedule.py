"""When eviction happens: after every prefill chunk, or once after a whole appended block."""

from contextlib import nullcontext
from dataclasses import replace
from types import SimpleNamespace

import pytest
from test_controls import BRANCH, NATIVE, Engine, arm, compacting_engine, experiment, run, settings

from comet.config import Experiment
from comet.engine import retention_target
from comet.errors import UnsupportedPath


def test_schedule_round_trips_and_is_serialized_only_when_set():
    plain = experiment([arm()])
    first = experiment([arm(eviction_schedule="first_turn")])
    turn = experiment([arm(eviction_schedule="turn")])
    assert len({plain.digest, first.digest, turn.digest}) == 3
    assert experiment([arm(eviction_schedule="chunk")]).digest == plain.digest
    assert "eviction_schedule" not in plain.to_dict()["conditions"][0]
    assert turn.to_dict()["conditions"][0]["eviction_schedule"] == "turn"
    assert Experiment.from_dict(first.to_dict()).digest == first.digest


@pytest.mark.parametrize(
    "conditions,options",
    [
        ([arm(eviction_schedule="sometimes")], {}),
        ([arm(eviction_schedule=True)], {}),
        ([arm(method="full", retention=1.0, eviction_schedule="turn")], {}),
        ([arm(eviction_schedule="turn")], {"changes": {"engine": NATIVE}}),
        ([arm(eviction_schedule="first_turn")], {"changes": BRANCH}),
    ],
)
def test_schedule_is_rejected_where_it_is_undefined(conditions, options):
    with pytest.raises(ValueError):
        experiment(conditions, **options)


def test_schedule_is_part_of_the_policy_fingerprint_only_when_set():
    plain = settings()
    turn = settings(eviction_schedule="turn")
    assert settings(eviction_schedule="chunk").fingerprint() == plain.fingerprint()
    assert len({plain.fingerprint(), turn.fingerprint(), settings(eviction_schedule="first_turn").fingerprint()}) == 3
    assert turn.fingerprint(policy=False) == plain.fingerprint(policy=False)
    with pytest.raises(ValueError):
        settings(eviction_schedule="later")
    with pytest.raises(ValueError):
        settings(method="full", retention=1.0, eviction_schedule="turn")


def test_runner_passes_and_records_the_schedule_only_when_set(tmp_path):
    class Scheduled(Engine):
        supports_eviction_schedule = True

    config = experiment(
        [
            arm("plain"),
            arm("first", eviction_schedule="first_turn"),
            arm("pinned", eviction_schedule="turn", protect_prompt=True),
        ]
    )
    cells, engine = run(config, tmp_path, engine_type=Scheduled)
    assert engine.policies == [
        ("agentkv", 0.5, {}),
        ("agentkv", 0.5, {"eviction_schedule": "first_turn"}),
        ("agentkv", 0.5, {"eviction_schedule": "turn", "protected_prefix_tokens": 4}),
    ]
    plain, first, pinned = (cell["attempts"][0] for cell in cells)
    assert "eviction_schedule" not in plain and "eviction_schedule" not in cells[0]["condition"]
    assert first["eviction_schedule"] == "first_turn" and pinned["eviction_schedule"] == "turn"
    assert all(a["status"] == "completed" for c in cells for a in c["attempts"])


def test_runner_refuses_a_schedule_the_engine_cannot_apply(tmp_path):
    config = experiment([arm("turn", eviction_schedule="turn")])
    with pytest.raises(UnsupportedPath, match="when eviction happens"):
        run(config, tmp_path)


def stub_engine(schedule, method="agentkv"):
    """The real generate and schedule logic over a forward pass that only logs."""
    from comet.engine.hybrid import HybridEngine

    engine = HybridEngine.__new__(HybridEngine)
    retention = 1.0 if method == "full" else 0.5
    engine.settings = settings(method=method, retention=retention, eviction_schedule=schedule)
    engine.torch = SimpleNamespace(inference_mode=nullcontext)
    engine.synchronize = lambda: None
    engine._check_deadline = lambda deadline: None
    engine.memory_stats = lambda: {}
    engine.tokenizer = SimpleNamespace(eos_token_id=-1)
    engine._raw, engine._events, engine._next_logits, engine.log = [], [], object(), []
    engine._sample = lambda temperature, top_p: 7

    def compact(**tags):
        engine.log.append(("compact", len(engine._raw)))
        engine._events.append({"logical_cached_tokens": len(engine._raw), **tags})
        return 0.25

    def forward(tokens, deadline, progress, *, prefill, compact=True):
        engine._raw.extend(tokens)
        engine.log.append(("prefill" if prefill else "decode", len(tokens)))
        if compact:
            engine._compact()

    engine._compact, engine._forward = compact, forward
    return engine


def compactions(engine):
    return [size for kind, size in engine.log if kind == "compact"]


def test_chunk_schedule_compacts_after_every_chunk_and_token():
    engine = stub_engine("chunk")
    engine.generate([0] * 300, 2, 0, 1.0, deadline=0)
    assert compactions(engine) == [128, 256, 300, 301, 302]
    assert all("deferred_tokens" not in event for event in engine._events)


def test_first_turn_schedule_defers_only_the_first_block():
    engine = stub_engine("first_turn")
    result = engine.generate([0] * 300, 2, 0, 1.0, deadline=0)
    assert engine.log[:4] == [("prefill", 128), ("prefill", 128), ("prefill", 44), ("compact", 300)]
    assert compactions(engine) == [300, 301, 302]
    assert engine._events[0] == {"logical_cached_tokens": 300, "deferred_tokens": 300}
    assert result.prompt_tokens == 0 and engine.last_generation["compaction_seconds"] == 0.25
    engine.log.clear()
    engine.generate([0] * 200, 1, 0, 1.0, deadline=0)
    assert compactions(engine) == [430, 502, 503]
    assert sum("deferred_tokens" in event for event in engine._events) == 1


def test_turn_schedule_defers_every_block_and_leaves_decoding_alone():
    engine = stub_engine("turn")
    engine.generate([0] * 300, 2, 0, 1.0, deadline=0)
    engine.generate([0] * 200, 1, 0, 1.0, deadline=0)
    engine.generate([], 1, 0, 1.0, deadline=0)
    assert compactions(engine) == [300, 301, 302, 502, 503, 504]
    deferred = [e["deferred_tokens"] for e in engine._events if "deferred_tokens" in e]
    assert deferred == [300, 200]


def test_full_cache_ignores_the_deferred_path():
    engine = stub_engine("chunk", method="full")
    engine.settings = SimpleNamespace(
        method="full", eviction_schedule="turn", prefill_chunk_tokens=128, max_context_tokens=1024
    )
    engine.generate([0] * 300, 1, 0, 1.0, deadline=0)
    assert compactions(engine) == [128, 256, 300, 301]


def scheduled_engine(method, schedule):
    """Installed selectors over random entries, read through the schedule."""
    engine, _ = compacting_engine(method, 0)
    engine.settings = replace(engine.settings, eviction_schedule=schedule)
    torch = engine.torch
    heads, width = engine.text_config.num_key_value_heads, engine.text_config.head_dim

    def forward(tokens, deadline, progress, *, prefill, compact=True):
        count = len(tokens)
        added = torch.arange(len(engine._raw), len(engine._raw) + count)[None].expand(heads, -1)
        for index, layer in zip(engine.attention_layers, engine.cache.layers, strict=True):
            layer.keys = torch.cat([layer.keys, torch.randn(1, heads, count, width)], dim=2)
            layer.values = torch.cat([layer.values, torch.randn(1, heads, count, width)], dim=2)
            previous = engine._positions.get(index)
            engine._positions[index] = (
                added.clone() if previous is None else torch.cat([previous, added], dim=1)
            )
        engine._raw.extend(tokens)
        if compact:
            progress["compaction_seconds"] += engine._compact()

    engine._forward = forward
    engine._check_deadline = lambda deadline: None
    return engine


@pytest.mark.parametrize("method", ["agentkv", "rkv", "streamingllm"])
def test_deferred_first_turn_equals_one_selection_over_the_whole_turn(method):
    deferred = scheduled_engine(method, "first_turn")
    deferred._read([0] * 300, 0, deferred._progress())
    # The rebuild path: the whole block prefilled without compaction, then one selection.
    whole = scheduled_engine(method, "chunk")
    whole._prefill([0] * 300, 0, whole._progress(), compact=False)
    whole._compact()
    target = retention_target(300, 0.5, method)
    assert deferred.cache.get_seq_length() == whole.cache.get_seq_length() == target
    for index in deferred.attention_layers:
        assert deferred.torch.equal(deferred._positions[index], whole._positions[index])
    assert deferred._events == [
        {
            "logical_cached_tokens": 300,
            "physical_before": 300,
            "target_tokens": target,
            "deferred_tokens": 300,
        }
    ]
    # Later blocks are compacted chunk by chunk again.
    deferred._read([0] * 300, 0, deferred._progress())
    assert [e["logical_cached_tokens"] for e in deferred._events[1:]] == [428, 556, 600]


@pytest.mark.parametrize("method", ["agentkv", "rkv", "streamingllm"])
def test_turn_schedule_meets_the_target_before_and_during_decoding(method):
    engine = scheduled_engine(method, "turn")
    progress = engine._progress()
    for block in (300, 200, 40):
        before = len(engine._events)
        engine._read([0] * block, 0, progress)
        events = engine._events[before:]
        assert [event["deferred_tokens"] for event in events] == [block]
        assert events[0]["logical_cached_tokens"] == len(engine._raw)
        for _ in range(5):
            assert engine.cache.get_seq_length() == retention_target(len(engine._raw), 0.5, method)
            engine._forward([0], 0, progress, prefill=False)
    assert all(
        "deferred_tokens" in event or event["physical_before"] - event["target_tokens"] == 1
        for event in engine._events
    )
