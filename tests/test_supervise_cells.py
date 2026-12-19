import importlib.util
import json
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/supervise_cells.py"
spec = importlib.util.spec_from_file_location("supervise_cells", SCRIPT)
supervisor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(supervisor)


def test_hard_deadline_resumes_without_replaying_and_preserves_segment_limit(tmp_path):
    ids = ["old", "new", "already_done", "stuck", "next"]
    manifest = {
        "config": {"budget_seconds": 0.2},
        "cells": [{"id": name, "path": f"{name}.json"} for name in ids],
    }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    for name in ("old", "already_done"):
        (tmp_path / f"{name}.json").write_text('{"completed":true,"inflight":false}')
    script = tmp_path / "worker.py"
    script.write_text(
        """import json, sys, time
from pathlib import Path
d = Path(sys.argv[1])
def write(name, done):
    path = d / (name + '.json')
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(dict(completed=done, inflight=not done, elapsed_seconds=0)))
    temp.replace(path)
if '--resume' in sys.argv:
    assert sys.argv[sys.argv.index('--max-cells') + 1] == '2'
    assert not json.loads((d / 'stuck.json').read_text())['completed']
    write('stuck', True)
    write('next', True)
else:
    write('new', True)
    write('stuck', False)
    time.sleep(15)
"""
    )
    code = supervisor.supervise(
        tmp_path, [sys.executable, str(script), str(tmp_path), "--max-cells", "3"],
        poll=0.01, grace=0.05,
    )
    assert code == 0
    event = json.loads((tmp_path / "deadline-events.jsonl").read_text())
    assert event["cell_id"] == "stuck"
    assert json.loads((tmp_path / "next.json").read_text())["completed"]
    assert (tmp_path / "old.json").read_text() == '{"completed":true,"inflight":false}'


def test_inherited_attempt_is_left_for_runner_and_unrelated_failure_is_propagated(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps({
        "config": {"budget_seconds": 0.01}, "cells": [{"id": "old", "path": "cell.json"}],
    }))
    (tmp_path / "cell.json").write_text('{"completed":false,"inflight":true,"elapsed_seconds":0}')
    command = [sys.executable, "-c", "import time; time.sleep(0.15); raise SystemExit(7)"]
    assert supervisor.supervise(tmp_path, command, poll=0.01, grace=0.01) == 7
    assert not (tmp_path / "deadline-events.jsonl").exists()
