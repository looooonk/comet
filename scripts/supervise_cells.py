#!/usr/bin/env python3
"""Enforce cell deadlines outside the experiment interpreter on POSIX workers."""

import argparse
import contextlib
import fcntl
import json
import os
import signal
import subprocess
import time
from pathlib import Path


def read_json(path):
    try:
        return json.loads(path.read_bytes())
    except FileNotFoundError:
        return None


class CellProgress:
    def __init__(self, output):
        self.output = output
        self.index = 0
        self.deadline = None
        self.inherited = set()
        self.already_closed = set()
        self.manifest = read_json(self.output / "manifest.json")
        if self.manifest:
            for entry in self.manifest["cells"][self.index:]:
                cell = read_json(self.output / entry["path"])
                if cell and cell["completed"]:
                    self.already_closed.add(entry["id"])
                elif cell and cell["inflight"]:
                    self.inherited.add(entry["id"])

    def refresh(self):
        if self.manifest is None:
            self.manifest = read_json(self.output / "manifest.json")
        if self.manifest is None:
            return None
        cells = self.manifest["cells"]
        while self.index < len(cells):
            entry = cells[self.index]
            cell = read_json(self.output / entry["path"])
            if cell is None or not cell["completed"]:
                return entry, cell
            self.index += 1
            self.deadline = None
        return None

    def overdue(self, grace):
        current = self.refresh()
        if current is None:
            return None
        entry, cell = current
        # The runner retires an inherited in-flight attempt after model startup.
        if not cell or not cell["inflight"] or entry["id"] in self.inherited:
            return None
        now = time.monotonic()
        if self.deadline is None:
            remaining = self.manifest["config"]["budget_seconds"] - cell["elapsed_seconds"]
            self.deadline = now + max(0, remaining) + grace
        if now >= self.deadline:
            return entry
        return None


def signal_group(worker, sig):
    with contextlib.suppress(ProcessLookupError):
        os.killpg(worker.pid, sig)


def supervise(output, command, *, poll=0.5, grace=5.0):
    progress = CellProgress(output)
    command = list(command)
    max_index = command.index("--max-cells") + 1 if "--max-cells" in command else None
    maximum = int(command[max_index]) if max_index is not None else None

    while True:
        worker = subprocess.Popen(command, start_new_session=True)
        try:
            killed = monitor(worker, progress, poll, grace)
        finally:
            if worker.poll() is None:
                signal_group(worker, signal.SIGKILL)
                worker.wait()
        if killed is None:
            return worker.returncode

        progress.inherited.add(killed["id"])
        if "--resume" not in command:
            command.append("--resume")
        if maximum is not None:
            prior = progress.manifest["cells"][:progress.index]
            consumed = sum(entry["id"] not in progress.already_closed for entry in prior)
            command[max_index] = str(maximum - consumed)


def monitor(worker, progress, poll, grace):
    while worker.poll() is None:
        entry = progress.overdue(grace)
        if entry is None:
            time.sleep(poll)
            continue

        # Freeze the journal writer before verifying that the same cell is still open.
        signal_group(worker, signal.SIGSTOP)
        _, status = os.waitpid(worker.pid, os.WUNTRACED)
        if not os.WIFSTOPPED(status):
            worker.returncode = os.waitstatus_to_exitcode(status)
            return None
        if progress.overdue(grace) != entry:
            signal_group(worker, signal.SIGCONT)
            continue
        event = {
            "at_unix": time.time(),
            "cell_id": entry["id"],
            "event": "external_deadline",
            "budget_seconds": progress.manifest["config"]["budget_seconds"],
            "teardown_grace_seconds": grace,
        }
        with (progress.output / "deadline-events.jsonl").open("a") as log:
            log.write(json.dumps(event) + "\n")
            log.flush()
            os.fsync(log.fileno())
        print(f"External deadline for {entry['id']}; resuming from its journal", flush=True)
        signal_group(worker, signal.SIGKILL)
        worker.wait()
        return entry
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not args.command or args.command[0] != "--" or len(args.command) < 2:
        parser.error("supply the runner command after --")
    args.output.mkdir(parents=True, exist_ok=True)

    def terminate(signum, _frame):
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, terminate)
    with (args.output / ".supervisor.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        code = supervise(args.output, args.command[1:])
        return code if code >= 0 else 128 - code


if __name__ == "__main__":
    raise SystemExit(main())
