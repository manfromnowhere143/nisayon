"""Show the boundary of the existing one-arm records with authored examples."""

from pathlib import Path
from tempfile import TemporaryDirectory

from nisayon.engine.budgets import DiagnosticLimits
from nisayon.engine.declarations import (
    begin_terminal,
    declare,
    finish_terminal,
    inspect_declaration,
)
from nisayon.engine.io import digest, file_digest, write_json

try:
    DiagnosticLimits(max_final_candidates=2)
except ValueError as error:
    print(error)
else:
    raise AssertionError("recheck protocol")

with TemporaryDirectory() as raw:
    base = Path(raw).resolve()
    for branch in ("A", "B"):
        config = {"candidate": branch}
        request = {
            "assignment": {
                "suite_id": "demo",
                "case_id": "same",
                "arm": branch,
                "frozen_inputs_sha256": digest({"expected_parent": "root"}),
            },
            "candidate": {"configuration": config, "configuration_sha256": digest(config)},
            "disposition": "claim_acceptance",
            "reason": "authored scope witness",
            "source": {"source": "authored"},
            "settings": {"expected_parent": "root"},
            "evidence_scope": "retained_development_demonstration",
            "evidence": [],
        }
        arm = base / branch
        ref = declare(arm, request, evidence_root=base)
        start = begin_terminal(arm, ref, evidence_root=base)
        shared = base / "evidence.json"
        if not shared.exists():
            write_json(shared, {"measurement": 42})
        evidence = [{"path": shared.name, "sha256": file_digest(shared)}]
        finish_terminal(arm, start, evidence, evidence_root=base)
        view = inspect_declaration(arm, evidence_root=base)
        print(
            branch,
            "same parent, same evidence",
            view["state"],
            view["findings"],
            view["acceptance"],
        )

root, v1, v2, tolerance = 90, 88, 86, 3
assert v1 >= root - tolerance and v2 >= v1 - tolerance and v2 < root - tolerance
print("authored percentages: 90 -> 88 -> 86 both pass predecessor, final violates root")
