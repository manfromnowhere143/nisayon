"""Optional raw-store comparison. Needs the original Lift v3 execution directory."""

import hashlib
import json
import runpy
import sys
import tempfile
from itertools import chain
from pathlib import Path

from nisayon import __version__
from nisayon.evaluation.decision import evaluate_bundle
from nisayon.evaluation.external import assess_inventory, native_inventory
from nisayon.evaluation.first_case import read_document
from nisayon.evaluation.fixtures import synthetic_trace_digests


def extra(source):
    # Adaptive probes after the fixed panel. A remaining row can be structurally complete.
    doc = read_document(source)
    last = doc["runs"][-1]
    last["trace"].pop()
    yield "tail_removed_extra", None, doc
    last["task_outcome"] = "failed"
    yield "tail_and_summary_extra", None, doc


def main(root, raw):
    bundle = root / "docs/experiments/results/lift-v3/bundle.json.gz"
    manifest = hashlib.sha256((raw / "artifact-manifest.json").read_bytes()).hexdigest()
    if manifest != "b75849c19230a0a7d131b4aebf8e12aebb1b8ccaeba69e84a2427bf92c4a32e9":
        raise ValueError("Expected the original Lift v3 execution manifest")
    panel = runpy.run_path(str(Path(__file__).with_name("compare.py")))["panel"]
    guard = synthetic_trace_digests()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "bundle.json"
        for name, _, doc in chain(panel(bundle), extra(bundle)):
            with path.open("w") as f:
                json.dump(doc, f, separators=(",", ":"))
            screen = assess_inventory(native_inventory(doc))["repair_comparison_applicable"]
            result = evaluate_bundle(path, raw, guard, [])
            if name == "original" and result["decision"] != "accepted":
                raise ValueError("Original control did not reproduce. Check the execution store.")
            print(
                json.dumps(
                    dict(
                        version=__version__,
                        test=name,
                        screen=screen,
                        decision=result["decision"],
                        reasons=sorted({r["code"] for r in result["reasons"]}),
                        wall_s=result["evaluation_wall_s"],
                    )
                ),
                flush=True,
            )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
