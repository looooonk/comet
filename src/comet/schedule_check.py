"""Declared gates of the eviction-schedule smoke runs, read from saved attempts.

Conditions are those of documents/records/qwen9b/a6000-schedule-design.md and, for the
reference schedule and the entry budget, a6000-published-schedule-design.md. The check reads
retention events, token counts and final memory counts only; it never reads outcomes or
evaluator output.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from comet.eviction_profile import reference_profile, target_of


def _reference_violations(attempt: dict, trajectory: dict, events: list[dict], target) -> list[str]:
    """A reference-schedule attempt must record exactly the selections its calls make."""
    if any("turn_generated_tokens" not in event for event in events):
        return ["a selection ran outside the decode trigger"]
    calls = trajectory.get("generation_calls")
    if calls is None:
        return ["the trajectory does not record its generation calls"]
    try:
        reference_profile(calls, events, target, failed=bool(attempt.get("generation_failures")))
    except ValueError:
        return ["recorded selections are not those the reference schedule makes"]
    return []


def violations(attempt: dict, trajectory: dict, retention: float = 0.5) -> list[str]:
    """Why one saved attempt breaks the schedule it records; empty when it does not."""
    schedule = attempt.get("eviction_schedule", "chunk")
    budget = attempt.get("entry_budget")
    target = target_of(budget, retention)
    events = trajectory.get("retention_events", [])
    deferred = [index for index, event in enumerate(events) if "deferred_tokens" in event]
    completed = attempt.get("status") == "completed"
    found = []
    if schedule != "reference" and any("turn_generated_tokens" in event for event in events):
        found.append("an attempt outside the reference schedule recorded a decode-trigger selection")
    if budget and any(
        event["target_tokens"] != target(event["logical_cached_tokens"]) for event in events
    ):
        found.append("a selection did not end at the entry budget")
    if schedule == "chunk":
        if deferred:
            found.append("an unscheduled attempt recorded a deferred compaction")
        return found
    if schedule == "reference":
        # Between selections the cache exceeds its target, so the final count is not checked.
        return found + _reference_violations(attempt, trajectory, events, target)
    # A transcript that never passed its budget has nothing to compact.
    if completed and not events:
        if not budget or attempt["metrics"]["logical_cached_tokens"] > budget:
            found.append("a completed scheduled attempt recorded no compaction")
    if schedule == "first_turn" and events:
        first = events[0]
        whole = first.get("deferred_tokens") == first["logical_cached_tokens"]
        if not whole or first["physical_before"] != first["logical_cached_tokens"]:
            found.append("the first compaction did not see the whole first turn")
        if deferred[1:]:
            found.append("a block after the first turn was deferred")
    if schedule == "turn":
        # An untagged event is a decoded token, which evicts one entry, or the one allowed rebuild.
        large = sum(
            "deferred_tokens" not in event
            and event["physical_before"] - event["target_tokens"] != 1
            for event in events
        )
        if large > attempt.get("rebuilds", 0):
            found.append("a block was compacted before all of it was read")
    if completed:
        metrics = attempt["metrics"]
        held, logical = metrics["retention_target_tokens"], metrics["logical_cached_tokens"]
        if metrics["physical_cached_tokens"] != held:
            found.append("the attempt did not end holding its target")
        if held != target(logical):
            found.append(
                "the final target is not the entry budget"
                if budget
                else "the final target is not the configured share of the transcript"
            )
    return found


def check(run: Path, expected: tuple[str, ...], retention: float = 0.5) -> dict:
    rows = []
    for path in sorted(run.rglob("attempt.json")):
        attempt = json.loads(path.read_text())
        trajectory = json.loads((path.parent / "trajectory.json").read_text())
        rows.append(
            {
                "attempt": path.parent.relative_to(run).as_posix(),
                "eviction_schedule": attempt.get("eviction_schedule", "chunk"),
                "entry_budget": attempt.get("entry_budget"),
                "status": attempt.get("status"),
                "retention_events": len(trajectory.get("retention_events", [])),
                "violations": violations(attempt, trajectory, retention),
            }
        )
    seen = {row["eviction_schedule"] for row in rows}
    missing = sorted(set(expected) - seen)
    # A reference-schedule run in which the trigger never cut the cache did not exercise it.
    selecting = sum(
        row["eviction_schedule"] == "reference" and row["retention_events"] > 0 for row in rows
    )
    exercised = "reference" not in expected or selecting > 0
    # The unchanged arm of a smoke run names neither a schedule nor a budget.
    unchanged = sum(row["eviction_schedule"] == "chunk" and not row["entry_budget"] for row in rows)
    exercised = exercised and ("chunk" not in expected or unchanged > 0)
    clean = not any(row["violations"] for row in rows)
    return {
        "attempts": len(rows),
        "by_schedule": {name: sum(row["eviction_schedule"] == name for row in rows) for name in sorted(seen)},
        "schedules_without_attempts": missing,
        "reference_attempts_with_a_selection": selecting,
        "unchanged_attempts": unchanged,
        "passed": bool(rows) and not missing and exercised and clean,
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--expect", nargs="+", default=["chunk", "first_turn", "turn"])
    parser.add_argument("--retention", type=float, default=0.5)
    args = parser.parse_args()
    result = check(args.run, tuple(args.expect), args.retention)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(f"{result['attempts']} attempts, passed: {result['passed']}")
    raise SystemExit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
