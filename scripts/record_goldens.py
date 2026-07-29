"""Regenerate golden traces for every example.

Run from the repo root: ``uv run python scripts/record_goldens.py``

Recording is idempotent. Golden run ids are deterministic (``golden-<example>``)
so that derived object ids (policy decisions, evidence, artifacts) are stable
across re-recordings, and committed goldens are content-only, so no wall clock
reaches the file. Regenerating without an intentional behavior change leaves a
clean diff; whatever does show up is a real digest change.
"""

from pathlib import Path

from aro_runtime import discover_examples, record_golden

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    for example in discover_examples(ROOT / "examples").values():
        trace_path = example.dir / "golden" / "trace.jsonl"
        run = record_golden(example)
        print(
            f"recorded {trace_path.relative_to(ROOT)} ({run.status.value}, {len(run.steps)} steps)"
        )


if __name__ == "__main__":
    main()
