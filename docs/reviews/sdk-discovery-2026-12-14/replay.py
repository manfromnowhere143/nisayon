"""Replay a frozen corpus from a matching source tree with the installed SDK.

Run from an empty directory. Source data paths are relative to the supplied
root. These pins reproduce a repository snapshot, without independent custody.
"""

import hashlib
import json
import sys
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def audit(root, inputs):
    from nisayon.review import ReviewError, identify, review

    responses = []
    for row in inputs:
        p = root / row["path"]
        pin = row["sha256"]
        identity = identify(p, expected_sha256=pin)
        if identity["format"] != row["format"]:
            raise ValueError(f"Unexpected version for {p}")
        result = {"path": row["path"], "reader": identity["reader"]}
        try:
            report = review(p, expected_sha256=pin, checkpoint=row.get("checkpoint"))
        except ReviewError as exc:
            result["status"] = exc.kind
        else:
            result.update(
                status=report["status"],
                code=report["exit_code"],
                software=report["software_decision"],
                deployment=report["deployment_decision"],
            )
            result["differing_fields"] = report["differing_fields"]
            body = report["result"].copy()
            if result["reader"] == "qualification":
                # The inspecting version and implementation legitimately change.
                body["assessment"] = {
                    k: v for k, v in body["assessment"].items() if k != "assessment_tool"
                }
            result["result_sha256"] = digest(
                json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
            )
        responses.append(result)
    return responses


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    rows = audit(Path(sys.argv[1]).resolve(), json.loads((here / "inputs.json").read_bytes()))
    expected = json.loads((here / "responses.json").read_bytes())
    if rows != expected:
        raise ValueError("Current responses differ from the recorded reader comparison")
    from collections import Counter

    print(json.dumps(Counter(row["status"] for row in rows), sort_keys=True))
