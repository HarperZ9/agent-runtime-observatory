"""Committed goldens are content-only: re-recording an unchanged example is a
no-op, and a golden moves only for the content behind one of its own digests."""

import json
import shutil

from aro_runtime import discover_examples, record_golden

EXAMPLES = ["coding-agent-run", "document-research-run", "policy-violation-run"]
MUTATED = "coding-agent-run"


def _record_all(root):
    """Re-record every golden under ``root`` and return {example: trace text}."""
    traces = {}
    for name, example in discover_examples(root).items():
        record_golden(example)
        traces[name] = (example.dir / "golden" / "trace.jsonl").read_text()
    return traces


def _events(trace):
    return [json.loads(line) for line in trace.splitlines() if line.strip()]


def _workspace_digest(trace):
    return _events(trace)[0]["header"]["workspace_digest"]


def _artifact_digests(trace):
    return [e["artifact"]["digest"] for e in _events(trace) if e["type"] == "artifact"]


def test_recording_twice_leaves_a_clean_diff(examples_dir, tmp_path):
    root = tmp_path / "examples"
    shutil.copytree(examples_dir, root)
    committed = {
        name: (examples_dir / name / "golden" / "trace.jsonl").read_text() for name in EXAMPLES
    }

    first = _record_all(root)
    second = _record_all(root)

    assert sorted(first) == EXAMPLES
    for name in EXAMPLES:
        assert first[name] == second[name], f"{name} golden is not stable across re-recordings"
        assert first[name] == committed[name], (
            f"{name} committed golden is stale; run scripts/record_goldens.py"
        )


def test_mutating_one_digest_changes_only_that_golden(examples_dir, tmp_path):
    root = tmp_path / "examples"
    shutil.copytree(examples_dir, root)
    before = _record_all(root)

    # A comment appended to the workspace file the run reads and patches: the
    # digests covering that file move, the run's behavior does not.
    source = root / MUTATED / "workspace" / "app.py"
    source.write_text(source.read_text() + "\n# drift\n")
    after = _record_all(root)

    assert after[MUTATED] != before[MUTATED]
    assert _workspace_digest(after[MUTATED]) != _workspace_digest(before[MUTATED])
    # The report artifact does not quote the appended line, so its digest holds:
    # a golden tracks content, not the fact that a re-recording happened.
    assert _artifact_digests(after[MUTATED]) == _artifact_digests(before[MUTATED])
    for name in EXAMPLES:
        if name != MUTATED:
            assert after[name] == before[name], f"{name} golden moved for an unrelated change"
