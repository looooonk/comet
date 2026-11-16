"""Declared gates of the eviction-schedule smoke run, read from saved attempts.

Conditions are those of documents/records/qwen9b/a6000-schedule-design.md. The check reads
retention events and final memory counts only; it never reads outcomes or evaluator output.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


def violations(attempt: dict, trajectory: dict, retention: float = 0.5) -> list[str]:
    """Why one saved attempt breaks the schedule it records; empty when it does not."""
    schedule = attempt.get("eviction_schedule", "chunk")
    events = trajectory.get("retention_events", [])
    deferred = [index for index, event in enumerate(events) if "deferred_tokens" in event]
    completed = attempt.get("status") == "completed"
    found = []
    if schedule == "chunk":
        if deferred:
            found.append("an unscheduled attempt recorded a deferred compaction")
        return found
    if completed and not events:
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
        target = metrics["retention_target_tokens"]
        if metrics["physical_cached_tokens"] != target:
            found.append("the attempt did not end holding its target")
        if target != math.ceil(metrics["logical_cached_tokens"] * retention):
            found.append("the final target is not the configured share of the transcript")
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
                "status": attempt.get("status"),
                "retention_events": len(trajectory.get("retention_events", [])),
                "violations": violations(attempt, trajectory, retention),
            }
        )
    seen = {row["eviction_schedule"] for row in rows}
    missing = sorted(set(expected) - seen)
    return {
        "attempts": len(rows),
        "by_schedule": {name: sum(row["eviction_schedule"] == name for row in rows) for name in sorted(seen)},
        "schedules_without_attempts": missing,
        "passed": bool(rows) and not missing and not any(row["violations"] for row in rows),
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
