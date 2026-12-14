"""Check the unpacked wheel without site packages, examples or the geometry search."""

import hashlib
import importlib.util
import json
import platform
import sys
from copy import deepcopy
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    if not sys.flags.isolated or not sys.flags.no_site or not __debug__:
        raise RuntimeError("run with -I -S and assertions enabled")
    directory = Path.cwd()
    sys.path.insert(0, str(directory / "unpacked"))
    absent = ["numpy", "mcp", "mujoco", "cv2", "examples", "experiments"]
    assert all(importlib.util.find_spec(name) is None for name in absent)

    from nisayon.engine.io import canonical_bytes
    from nisayon.instrumentation import _disks, planar
    from nisayon.instrumentation.drive import review_packet

    # Fail the process if review tries to invoke the optimizer.
    del _disks.minimum_power_support
    raw = Path("left12.json").read_bytes()
    proof = Path("proof.json").read_bytes()
    pins = {
        "contract_sha256": "a81727a5c72c4be972acf91e23537cdc89d7089e6b80eae9ce7076270a46c62b",
        "capture_sha256": "0aa892948456674ea15bf7108b7ba3118e21d0b553e4c55b609cb60a530f9676",
    }
    checked = planar.verify_planar(raw, proof, **pins)
    assert checked["status"] == "violated" and checked["reason"] == "no_common_translation"
    assert checked["physical_decision"] == "unresolved"
    assert canonical_bytes(json.loads(raw)) == raw

    rejected = {}
    for case in (
        "input_byte",
        "substitute_contract",
        "omit_observation",
        "alter_verdict",
        "alter_weight",
        "declare_physical",
        "missing_proof",
        "invent_center",
        "duplicate_slice",
    ):
        data = json.loads(raw)
        report = deepcopy(checked)
        expected = pins.copy()
        attempts = data["capture"]["attempts"]
        if case == "substitute_contract":
            data["contract"]["tolerance"] = 2_000_000
            data["capture"]["contract_sha256"] = sha(canonical_bytes(data["contract"]))
        elif case == "omit_observation":
            attempts.pop(44)
        elif case == "duplicate_slice":
            attempts[1]["raw_sha256"] = attempts[0]["raw_sha256"]
        elif case == "alter_verdict":
            report["status"] = "within_declared_bounds"
        elif case == "alter_weight":
            report["bounded"]["support"][0]["weight"]["numerator"] += 1
        elif case == "declare_physical":
            report["physical_decision"] = "accepted"
        elif case == "missing_proof":
            del report["unrestricted"]
        elif case == "invent_center":
            report["unrestricted"]["center"][1]["numerator"] += 1
        # Supply a new file pin for changes to the record structure so that a
        # checksum failure cannot stand in for validation of those edits.
        evidence = canonical_bytes(data)
        expected["capture_sha256"] = sha(evidence)
        if case == "input_byte":
            evidence += b" "
        try:
            planar.verify_planar(evidence, canonical_bytes(report), **expected)
        except ValueError as error:
            rejected[case] = str(error)
        else:
            raise RuntimeError(f"altered evidence passed for {case}")

    prior = review_packet(
        Path("pair.nisayon.zip"), "b316d9d7cc8abfadd08dd07e9c2a71815a7685abd18ed86f25e00095afb7a263"
    )
    assert prior["outcome"] == "unresolved" and prior["reasons"] == ["opposed_outcomes"]
    print(
        json.dumps(
            {
                "python": platform.python_version(),
                "absent": absent,
                "search_available": hasattr(_disks, "minimum_power_support"),
                "status": checked["status"],
                "reason": checked["reason"],
                "raw_sha256": sha(raw),
                "proof_sha256": sha(proof),
                "refusals": rejected,
                "previous_drive": prior["reasons"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
