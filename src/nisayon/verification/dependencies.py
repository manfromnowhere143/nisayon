"""Replay the declared two-stage workload through the installed applicability SDK."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from nisayon.engine.io import digest, file_digest, write_json
from nisayon.qualification import DependencyModel, EvidenceState, plan_applicability, record_check
from nisayon.qualification import applicability as sdk

DECLARATIONS = {"capture": "code", "score": "scoring", "unaffected": "metadata"}
SDK_SHA256 = "8e0e5f0838f7b2bf25be5eb2feb1c393b62b97adf8c986a4a07dde923c6573d5"


def actions(root: Path):
    if file_digest(Path(sdk.__file__)) != SDK_SHA256:
        raise ValueError("applicability implementation differs from the frozen SDK")
    definition = {
        "schema": sdk.MODEL_SCHEMA,
        "id": "fixed-weight",
        "scope": "Developer-specified simulation control with deliberately mutated declarations",
        "inputs": {
            name: {"kind": name if name != "metadata" else "other", "description": name}
            for name in ("code", "data", "runtime", "state", "scoring", "population", "metadata")
        },
        "checks": {
            "observe": {
                "kind": "observation",
                "depends_on": ["code", "data", "runtime", "state"],
                "refresh": "on_change",
            },
            "score": {
                "kind": "analysis",
                "depends_on": ["observe", "scoring"],
                "refresh": "on_change",
            },
            "confirm": {
                "kind": "confirmation",
                "depends_on": ["code", "data", "runtime", "state", "scoring", "population"],
                "refresh": "always",
            },
            "review": {
                "kind": "review",
                "depends_on": ["score", "confirm"],
                "refresh": "on_change",
            },
        },
        "decisions": {"study": {"depends_on": ["review"], "description": "Development only"}},
        "review": None,
    }
    identity = DependencyModel.from_dict(definition).definition_sha256
    with TemporaryDirectory() as output:
        folder = Path(output)
        review = folder / "definition-review.json"
        write_json(
            review,
            dict(
                schema="nisayon.qualification.dependency_review.v1",
                definition_sha256=identity,
                reviewer="author-control",
                coverage="reviewed_for_declared_scope",
                statement="Scope limited to a simulated dependency declaration, no independent approval.",
            ),
        )
        definition["review"] = dict(
            definition_sha256=identity,
            reviewer="author-control",
            artifact=dict(path=review.name, sha256=file_digest(review)),
        )
        model = DependencyModel.from_dict(definition)
        inputs = {key: digest(key) for key in definition["inputs"]}
        inputs["data"] = file_digest(root / "development" / "rows.jsonl.gz")
        state = EvidenceState.from_dict(
            dict(schema=sdk.STATE_SCHEMA, model_sha256=model.sha256, inputs=inputs, checks={})
        )
        for check in definition["checks"]:
            name = check + ".json"
            write_json(
                folder / name,
                dict(check=check, archive=inputs["data"], scope="routing control only"),
            )
            state = record_check(model, state, check, evidence_root=folder, artifact=name)
        out = {}
        for declaration, key in DECLARATIONS.items():
            plan = plan_applicability(
                model, state, inputs | {key: digest([key, "changed"])}, evidence_root=folder
            )
            out[declaration] = {name: entry["action"] for name, entry in plan["checks"].items()}
            if out[declaration]["confirm"] != "run" or out[declaration]["review"] != "run":
                raise ValueError("mandatory refresh bypassed")
        return out


if __name__ == "__main__":
    print(json.dumps(actions(Path(sys.argv[1])), indent=2, sort_keys=True))
