"""Recompute all retained decisions in the base Python profile."""

import argparse
import json
from collections import Counter
from pathlib import Path

from nisayon.engine.contact_review import review
from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import decode_json, file_digest

from .comparison import compare, read_scripts
from .design import DEVELOPMENT, TERMINAL, winner
from .guard_review import read_guards
from .service_review import read_service
from .transfer import compare_margins, transfer

PACKET = (
    Path(__file__).resolve().parents[3] / "docs/experiments/results/contact-transition-2026-12-14"
)
INDEX = "aef392f4e5d3836e7f5922e76a1e453e0d7a026e078a61d10936bfbd7565645b"


def costs(trials):
    totals = Counter()
    for t in trials:
        totals.update(t["cost"])
    return {
        "trials": len(trials),
        "ticks": sum(t["metrics"]["ticks"] for t in trials),
        "outcomes": dict(Counter(t["metrics"]["outcome"] for t in trials)),
        "cost": dict(totals),
    }


def recompute(folder, expected_index=INDEX):
    same(file_digest(folder / "index.json"), expected_index, "different study index")
    index = decode_json((folder / "index.json").read_bytes())

    def archive(key):
        p = folder / (key + ".nisayon.zip")
        same(file_digest(p), index[key]["sha256"], "unexpected archive")
        return p

    def campaign(key):
        return review(
            archive(key),
            expected_campaign=index[key]["campaign"],
            expected_checkpoint=index[key]["checkpoint"],
        )

    fixed = campaign("fixed")
    live = campaign("live")
    lost = campaign("interruption")
    for record in (fixed, live):
        same(record["plan"]["development"], DEVELOPMENT, "wrong investigation")
        same(record["plan"]["terminal"], TERMINAL, "wrong reservation")
    same(live["stages"][1]["candidate"], winner(fixed), "different proposal selected")
    same(
        live["stages"][2]["candidate"],
        dict(live["stages"][2]["against"], lift_mm=80),
        "wrong successor",
    )
    same(
        [s["role"] for s in live["stages"]],
        ["root", "change", "change", "confirm"],
        "incomplete succession",
    )
    require(
        len(lost["interrupted"]) == 1 and lost["completed"][0]["assignment"]["try"] == 1,
        "no retained retry",
    )
    require(
        lost["last_observation"]["status"] == "commissioning_incomplete", "restoration inferred"
    )
    scripts = read_scripts(archive("scripts"), index["scripts"]["sha256"])
    comparison = compare(scripts, fixed)
    station = read_service(archive("station"), index["station"]["sha256"])
    fresh = read_service(archive("transfer"), index["transfer"]["sha256"], transfer=True)
    challenge = read_service(
        archive("challenge"), index["challenge"]["sha256"], transfer="challenge"
    )
    guards = read_guards(archive("guard"), index["guard"]["sha256"], live, challenge)

    totals = {
        key: costs(c["completed"])
        for key, c in (("fixed", fixed), ("live", live), ("interruption", lost))
    }
    for key, block in {**scripts, **guards}.items():
        totals[key] = costs(block["trials"])
    for key, block in (("station", station), ("transfer", fresh), ("challenge", challenge)):
        totals[key] = costs(
            [{**row, "metrics": row["metrics_at_30_mm"]} for row in block["trials"]]
        )
        totals[key]["relative_to_30_mm"] = totals[key].pop("outcomes")
    return {
        "records_recomputed": True,
        "hardware": "unobserved",
        "total_returned": sum(t["trials"] for t in totals.values()),
        "interrupted_native_attempts": len(lost["interrupted"]),
        "comparison": comparison,
        "live": [
            {key: stage[key] for key in ("role", "candidate", "outcome", "reason", "gain_m")}
            for stage in live["stages"]
        ],
        "accepted_development": live["accepted_development"],
        "confirmation": live["confirmation"],
        "last_observation": live["last_observation"],
        "after_interruption": lost["last_observation"],
        "radii_half_um": {
            name: {k: v["boundary"].get("radius_half_um") for k, v in group["designs"].items()}
            for name, group in (
                ("development", station),
                ("transfer", fresh),
                ("challenge", challenge),
            )
        },
        "transfer": transfer(station, fresh),
        "margin_challenge": compare_margins(station, challenge),
        "strict": [t["retry"] for t in guards["refine"]["trials"] if t["retry"]],
        "deadline": [t["retry"] for t in guards["deadline"]["trials"]],
        "accounting": totals,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=PACKET)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    try:
        result = recompute(args.directory)
    except (ValueError, TypeError, KeyError, IndexError, ArithmeticError) as exc:
        print(json.dumps({"records_recomputed": False, "error": str(exc)}))
        return 1
    except OSError as exc:
        parser.error(str(exc))
    if not args.full:
        result = {
            k: result[k]
            for k in (
                "records_recomputed",
                "total_returned",
                "interrupted_native_attempts",
                "live",
                "confirmation",
                "last_observation",
                "hardware",
            )
        }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
