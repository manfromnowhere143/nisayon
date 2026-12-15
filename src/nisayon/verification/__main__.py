"""Reproduce development tables and verify the simulation certificate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from nisayon.engine.io import canonical_bytes, decode_json, file_digest

from .frame import evaluate

ROOT = Path("docs/reviews/verification-2026-12-15")
INPUTS = (
    "registration.json",
    "DESIGN.md",
    "dev-seeds.json",
    "relative.json",
    "sdk.json",
    "pilot/rows.jsonl.gz",
    "pilot/receipt.json",
    "development/rows.jsonl.gz",
    "development/receipt.json",
)


def record(root, frame, oc):
    return dict(
        schema="nisayon.fixed_weight.certificate.v1",
        deployment="unresolved",
        reserved="closed",
        inputs={key: file_digest(root / key) for key in INPUTS},
        tables={key: file_digest(root / key) for key in ("frame.json", "operating.json")},
        estimands=[
            "decision agreement on 120 exposed blocks",
            "one-change joint success and three paired probability differences under a conditional mean model",
        ],
        selection="development only",
        alpha=dict(accept=0.05, reject=0.05, local_reject=0.0125),
        p0=0.9,
        loss=0.05,
        cap=300,
        observed_blocks=120,
        assumptions={
            "paired_initial_state": "matched",
            "metadata_null": "trace matched",
            "reset_independence": "unverified",
            "conditional_means": "unverified",
            "history_outside_supplied_log": "unverified",
            "wrong_declarations": "included",
            "monitor_flags_by_case": {c["case"]: c["rates"]["5"]["flags"] for c in frame["cases"]},
            "serial_misuse": "failed stress control",
            "physical_measurement": "unqualified",
            "complete_cost": "unobserved",
            "independent_custody": "unverified",
        },
        power=[
            {
                key: r[key]
                for key in (
                    "name",
                    "paths",
                    "accept",
                    "reject",
                    "unresolved",
                    "bounds",
                    "monitor_holds",
                    "g1",
                )
            }
            for r in oc["scenarios"]
        ],
        G1=oc["eligible"],
        A2=None,
        classes={
            name: {k: v for k, v in group.items() if k != "arms"}
            for name, group in frame["classes"].items()
        },
        arms=frame["overall"]["arms"],
        decision=frame["overall"]["state"],
        reviews={"statistician": None, "robotics_owner": None},
    )


def compare(path, value, create):
    data = canonical_bytes(value) + b"\n"
    if create:
        with path.open("xb") as f:
            f.write(data)
    elif path.read_bytes() != data:
        raise ValueError(f"reproduction differs for {path.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("mutate", "verify", "replicate", "record"))
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    root = args.root
    frame = evaluate(root)
    if args.command == "mutate":
        for c in frame["cases"]:
            for k, v in c["declarations"].items():
                if c["actual"] != k:
                    print(
                        json.dumps(
                            dict(
                                case=c["case"],
                                actual=c["actual"],
                                declared=k,
                                changed=v["changed"],
                                truth=c["truth"],
                                decisions={key: a["decision"] for key, a in v["arms"].items() if a},
                            )
                        )
                    )
        return
    create = args.command == "record"
    compare(root / "frame.json", frame, create)
    if args.command == "verify":
        oc = decode_json((root / "operating.json").read_bytes())
    else:
        from .operating import study

        oc = study(args.workers)
        compare(root / "operating.json", oc, create)
    result = record(root, frame, oc)
    compare(root / "certificate.json", result, create)
    print(
        json.dumps(
            dict(
                decision=result["decision"],
                G1=result["G1"],
                classes=result["classes"],
                reserved=result["reserved"],
                regenerated_paths=args.command != "verify",
            ),
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
