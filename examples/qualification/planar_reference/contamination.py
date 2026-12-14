"""Single unrestricted residual per image or one whole exposure per pooled fold."""

import argparse
import json
from pathlib import Path

from nisayon.engine.io import canonical_bytes, decode_json, digest, write_json
from nisayon.instrumentation.planar import audit_planar, verify_planar

from .conventional import intersection
from .study import RESULTS, SCALE, _cases


def _review(packet, pins):
    raw = canonical_bytes(packet)
    expected = {k: pins[k] for k in ("contract_sha256", "capture_sha256")}
    report = audit_planar(raw, **expected)
    if digest(report) != pins["report_sha256"]:
        raise ValueError("original certificate changed")
    return report


def _challenge(packet, report, pooled):
    """Every admissible explanation must hit this proof's positive support."""
    plan = packet["contract"]
    capture = packet["capture"]
    observed = [row for row in capture["attempts"] if row["status"] == "observed"]

    def group(key):
        return key.rsplit("_", 1)[0] if pooled else key

    groups = sorted({group(row["trial_id"]) for row in observed})
    if len(observed) != (54 * len(groups) if pooled else 54):
        raise ValueError("unexpected exposure structure")
    required = sorted(
        {group(t["trial_id"]) for t in report["bounded"]["support"] if t["trial_id"] is not None}
    )
    radii = {r["trial_id"]: r["local_radius"] for r in plan["planned_trials"]}
    hits = {}
    ordinary = []
    for omit in groups:
        # Exhaustive conventional comparison. The reference disk is always present.
        retained = [
            (*r["xy"], plan["tolerance"] + radii[r["trial_id"]])
            for r in observed
            if group(r["trial_id"]) != omit
        ]
        if intersection([*retained, (0, 0, plan["shared_radius"])])[1]:
            ordinary.append(omit)
        if omit not in required:
            continue
        # Hypothetical deletion. Preserve the entire plan and any prior missing rows.
        rows = [
            row
            for row in capture["attempts"]
            if row["status"] != "observed" or group(row["trial_id"]) != omit
        ]
        control = {
            **packet,
            "capture": {**capture, "origin": "exposed_control", "attempts": rows},
        }
        raw = canonical_bytes(control)
        expected = dict(contract_sha256=report["contract_sha256"], capture_sha256=digest(control))
        trial = audit_planar(raw, **expected)
        verify_planar(raw, canonical_bytes(trial), **expected)
        if trial["status"] not in {"unresolved", "violated"} or trial["observed"] != len(retained):
            raise ValueError("omission must never supply missing evidence")
        hits[omit] = {
            "remaining_feasible": trial["bounded"]["feasible"],
            "report_sha256": digest(trial),
        }
    explaining = [key for key, result in hits.items() if result["remaining_feasible"]]
    if ordinary != explaining:
        raise ValueError("omission decisions disagree")
    return {"groups": len(groups), "tested_support_groups": hits, "permits_fit": ordinary}


def _case(packet, pins, pooled):
    report = _review(packet, pins)
    return {
        "original": report["status"],
        "planned": report["planned"],
        "observed": report["observed"],
        "single_omission": _challenge(packet, report, pooled)
        if report["status"] == "violated"
        else None,
    }


def examine():
    original = decode_json((RESULTS / "results.json").read_bytes())["cases"]
    blocks = {"image": {}, "fold": {}}
    for key, packet in _cases():
        if packet["contract"]["tolerance"] != SCALE // 2:
            continue
        pooled = "-fold-" in key
        blocks["fold" if pooled else "image"][key] = _case(packet, original[key], pooled)
    summary = {}
    for kind, rows in blocks.items():
        challenged = [v["single_omission"] for v in rows.values() if v["single_omission"]]
        summary[kind] = {
            "assigned": len(rows),
            "violated": len(challenged),
            "still_impossible": sum(not v["permits_fit"] for v in challenged),
            "all_omissions": sum(v["groups"] for v in challenged),
            "support_omissions": sum(len(v["tested_support_groups"]) for v in challenged),
        }
    example = decode_json((RESULTS / "left12.json").read_bytes())
    pins = {
        "capture_sha256": "0aa892948456674ea15bf7108b7ba3118e21d0b553e4c55b609cb60a530f9676",
        "contract_sha256": "a81727a5c72c4be972acf91e23537cdc89d7089e6b80eae9ce7076270a46c62b",
        "report_sha256": "6450cb1ad69d6e4c378c75fc8d1d45f7d79959a127aaaf722d2344b774adf1c4",
    }
    return {"summary": summary, "blocks": blocks, "illustration": _case(example, pins, False)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    answer = examine()
    if args.out:
        write_json(args.out, answer)
    elif canonical_bytes(answer) != canonical_bytes(
        decode_json((RESULTS / "contamination.json").read_bytes())
    ):
        raise ValueError("single omission analysis changed")
    print(json.dumps(answer["summary"], indent=2))
    print(
        "Illustration, deletion permits a fit",
        answer["illustration"]["single_omission"]["permits_fit"],
    )


if __name__ == "__main__":
    main()
