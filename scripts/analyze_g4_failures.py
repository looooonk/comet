"""Audit scored G4 archives without extracting trajectories or exporting action text."""

import argparse
import csv
import hashlib
import json
import tarfile
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from comet.analysis.observations import recovery_summary
from comet.config import Triggers
from comet.policies import decide
from comet.trajectory_audit import summarize

ROOT = Path(__file__).resolve().parents[1] / "documents/records/qwen9b/l4-g4-test50"
POLICIES = ("never", "fixed", "dynamic")
LEVELS = (75, 50, 25)


def trajectory_info(data):
    turns = data["turns"]
    audit = summarize(data)
    calls = 0
    first = None
    invalid = 0
    failed = 0
    for turn in turns:
        if turn.get("action") is None:
            invalid += 1
            continue
        calls += 1
        if "Execution failed" in str(turn["observation"]):
            failed += 1
            if first is None:
                first = calls
    return {
        "tool_errors": failed,
        "invalid_actions": invalid,
        "first_failed_call": first,
        "first_error_turn": audit["first_error_turn"],
    }


def load_run(path, record):
    if hashlib.sha256(path.read_bytes()).hexdigest() != record["archive_sha256"]:
        raise ValueError(f"Unexpected archive digest for {path.name}")
    trajectories = {}
    scores = None
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            name = Path(member.name).relative_to(record["unit"])
            if name == Path("scores.json"):
                scores = json.load(archive.extractfile(member))
            elif name.name == "trajectory.json":
                trajectories[str(name.parent)] = trajectory_info(
                    json.load(archive.extractfile(member))
                )
    if not scores or scores["run_id"] != record["run_id"] or scores["status"] != "completed":
        raise ValueError(f"Missing or mismatched scores for {path.name}")
    return scores["cells"], trajectories


def outcome(attempt):
    if attempt["status"] == "completed":
        return "solved" if attempt["success"] else "unsolved"
    if attempt["status"] == "error":
        if not attempt["failure_reason"].startswith("AgentProtocolError:"):
            raise ValueError("Unexpected error type")
        return "protocol"
    return attempt["status"]


def summarize_group(pct, policy, pairs):
    cells = [cell for cell, _ in pairs]
    first = [cell["attempts"][0] for cell in cells]
    outcomes = Counter(map(outcome, first))
    tools = [info for _, info in pairs if info is not None]
    positions = [t["first_failed_call"] for t in tools if t["first_failed_call"] is not None]
    recovery = recovery_summary(cells)
    seconds = recovery["recorded_seconds"]
    triggers = [
        next((e["tool_calls"] for e in a.get("recovery_events", []) if e["triggered"]), None)
        for a in first
    ]
    return {
        "retention_pct": pct,
        "policy": policy,
        "cells": len(cells),
        "oracle_successes": sum(c["oracle_success"] for c in cells),
        **{
            k: outcomes[k]
            for k in ("solved", "unsolved", "timeout", "protocol", "context_limit", "interrupted")
        },
        "trajectories": len(tools),
        "with_tool_error": len(positions),
        "with_invalid_action": sum(t["invalid_actions"] > 0 for t in tools),
        "median_first_failed_call": median(positions) if positions else None,
        "first_triggered": sum(t is not None for t in triggers),
        "triggered_at_call_3": triggers.count(3),
        "dynamic_calls_met_context_never_met": sum(
            policy == "dynamic"
            and any(e["tool_calls"] >= 3 for e in a.get("recovery_events", []))
            and not any(e["context_tokens"] >= 6144 for e in a.get("recovery_events", []))
            for a in first
        )
        if policy == "dynamic"
        else None,
        "attempts": sum(len(c["attempts"]) for c in cells),
        "all_requests": recovery["requested_count"],
        "all_admitted": recovery["admitted_count"],
        "timed_requests": seconds["observed_requests"],
        "recorded_seconds_per_cell": round((seconds["value"] or 0) / len(cells), 3),
    }


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def timing_opportunities(pairs):
    """Replay decision predicates on unchanged, never-rebuild first attempts."""
    usable = [
        (c["attempts"][0], t)
        for c, t in pairs
        if t is not None and c["attempts"][0]["status"] != "interrupted"
    ]
    rows = []
    for name in ("never", "fixed-1", "fixed-2", "fixed-3", "fixed-4", "dynamic"):
        policy = name.split("-")[0]
        thresholds = Triggers(
            fixed_tool_calls=int(name[-1]) if policy == "fixed" else 4,
            dynamic_context_tokens=6144,
            dynamic_tool_calls=3,
            dynamic_rule="and",
        )
        reached = before_error = same_or_later = 0
        for attempt, traj in usable:
            for event in attempt["recovery_events"]:
                calls = event["tool_calls"]
                if decide(policy, thresholds, event["context_tokens"], calls, 0).triggered:
                    reached += 1
                    if traj["first_failed_call"] is not None:
                        if calls < traj["first_failed_call"]:
                            before_error += 1
                        else:
                            same_or_later += 1
                    break
        rows.append(
            dict(
                policy=name,
                observed=len(usable),
                threshold_reached=reached,
                with_tool_error=sum(t["first_failed_call"] is not None for _, t in usable),
                reached_before_first_failed_call=before_error,
                reached_after_error_observed=same_or_later,
            )
        )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    by_group = defaultdict(list)
    attempts = []
    with (ROOT / "artifacts.csv").open() as source:
        for record in csv.DictReader(source):
            cells, trajectories = load_run(args.runs / (record["unit"] + ".tar.gz"), record)
            for cell in cells:
                policy = cell["condition"]["recovery"]
                pct = round(100 * cell["condition"]["retention"])
                first = cell["attempts"][0]
                by_group[pct, policy].append((cell, trajectories.get(first["artifact_dir"])))
                for a in cell["attempts"]:
                    info = trajectories.get(a["artifact_dir"])
                    attempts.append(
                        {
                            "retention_pct": pct,
                            "policy": policy,
                            "task_id": cell["task_id"],
                            "seed": cell["seed"],
                            "attempt_index": a["attempt_index"],
                            "outcome": outcome(a),
                            "trajectory_saved": int(info is not None),
                            "first_failed_call": info and info["first_failed_call"],
                            "first_error_turn": info and info["first_error_turn"],
                            "tool_errors": info and info["tool_errors"],
                            "invalid_actions": info and info["invalid_actions"],
                        }
                    )
    rows = []
    keys = None
    for pct in LEVELS:
        for policy in POLICIES:
            pairs = by_group[pct, policy]
            observed = {(c["task_id"], c["seed"]) for c, _ in pairs}
            if keys is None:
                keys = observed
            if observed != keys or len(observed) != 150 or len(pairs) != 150:
                raise ValueError("Incomplete or unmatched task-seed set")
            rows.append(summarize_group(pct, policy, pairs))
    args.output.mkdir(parents=True, exist_ok=False)
    write_csv(args.output / "summary.csv", rows)
    write_csv(args.output / "attempts.csv", attempts)
    write_csv(args.output / "timing-opportunities.csv", timing_opportunities(by_group[50, "never"]))


if __name__ == "__main__":
    main()
