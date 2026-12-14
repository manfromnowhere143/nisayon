"""Challenge a warm session with two valid endings under the same accepted parent."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from unittest.mock import patch

from reference import check
from review import read

from nisayon.engine.io import decode_json, file_digest, write_json
from nisayon.engine.succession_review import BUNDLE, review_campaign
from nisayon.qualification.bundle import _read_bundle


def refusal(error, message, action):
    try:
        action()
    except error as exc:
        check(message in str(exc), "unexpected reason for refusal")
        return str(exc)
    raise RuntimeError("accepted the other history")


def exercise(folder):
    import run
    from comparison import clock, elapsed

    from nisayon.engine import slider_native
    from nisayon.engine import succession as api
    from nisayon.engine.declarations import DeclarationConflict

    start = clock()
    folder.mkdir(parents=True, exist_ok=False)
    path = folder / "current"
    store = api.CampaignSession(path)
    base = {"kp": 120, "kd": 10, "hold_ms": 1}

    def submit(report, proposal):
        return api.enroll(
            store,
            proposal,
            expected_parent=report["head"],
            expected_checkpoint=report["checkpoint"],
        )

    genesis = api.create_campaign(
        store, base, panels=[[0], [20], [40], [60]], known_mm_s=[-100, 50, 200]
    )
    restored = api.resume(store, submit(genesis, base))
    key = submit(restored, dict(base, kp=140))
    death = run._interrupt(store, key, folder)
    accepted = api.resume(store, key, since=death["pending"])
    token = submit(accepted, dict(base, kp=180, kd=5))
    prefix = api.resume(store, token, max_trials=5)
    check(len(prefix["active"]["trials"]) == 5, "wrong fork point")

    # Negative control only. Copy a stopped store to construct alternative evidence.
    # No condition in either copy may be credited as a new confirmation sample.
    other = folder / "other"
    shutil.copytree(path, other)
    left = api.resume(store, token, since=prefix["checkpoint"])
    check(api.inspect_campaign(store) == left, "prime the session")
    path.rename(folder / "complete")
    other.rename(path)
    original = slider_native.execute

    def missing(config, velocity):
        trace, cost = original(config, velocity)
        check(velocity == 40 and config == dict(base, kp=180, kd=5), "unexpected trial")
        trace["rows"][-1][0] = None
        return trace, cost

    with patch.object(slider_native, "execute", missing):
        right = api.resume(path, token, since=prefix["checkpoint"])
    check(api.inspect_campaign(store) == right, "returned a stale verdict")
    check(right["head"] == left["head"] == accepted["head"], "different accepted parent")
    stale = left["checkpoint"]
    refused = {
        "inspect": refusal(
            ValueError, "ancestry", lambda: api.inspect_campaign(store, since=stale)
        ),
        "retry": refusal(
            DeclarationConflict, "ancestry", lambda: api.resume(store, token, since=stale)
        ),
        "enroll": refusal(
            DeclarationConflict, "stale campaign", lambda: submit(left, left["accepted"])
        ),
    }
    check(api.inspect_campaign(store) == right, "refusal advanced history")
    archives = {}
    for label, report in (("masked", right), ("complete", left)):
        if label == "complete":
            path.rename(folder / "masked")
            (folder / "complete").rename(path)
        key = submit(report, report["accepted"])
        final = api.resume(store, key, since=report["checkpoint"])
        check(api.inspect_campaign(path) == final, "different cold report")
        archives[label] = api.export_campaign(
            store, folder / (label + ".nisayon.zip"), expected_checkpoint=final["checkpoint"]
        )
    write_json(
        folder / "control.json",
        {
            "driver": file_digest(Path(__file__)),
            "death": death,
            "refused": refused,
            "fork": prefix["checkpoint"],
            "archives": archives,
            "cost": elapsed(start),
        },
    )
    return file_digest(folder / "control.json")


def review(folder, pin):
    control = read(folder / "control.json", pin)
    check(control["driver"] == file_digest(Path(__file__)), "different control script")
    entries = control["archives"]
    traces = {}
    reports = {}
    for label, status in (("complete", "rejected"), ("masked", "unresolved")):
        item = entries[label]
        path = folder / (label + ".nisayon.zip")
        check(file_digest(path) == item["bundle_sha256"], "changed archive")
        report = review_campaign(
            path, expected_campaign=item["campaign"], expected_checkpoint=item["checkpoint"]
        )
        check(
            [s["status"] for s in report["stages"]]
            == ["supported", "supported", status, "supported"],
            "wrong history",
        )
        reports[label] = report
        _, raw, _ = _read_bundle(path, schema=BUNDLE, identity_field="campaign_sha256")

        # After two complete stages (one loss) and five results, both copies
        # commit the same last start. Only one observation is withheld.
        def event(i, raw=raw):
            return decode_json(raw[f"evidence/{i:04d}.json"])

        check(event(42)["previous"] == control["fork"], "different fork point")
        check(event(18)["previous"] == control["death"]["completed_prefix"], "different lost start")
        traces[label] = event(43)["data"]["trace"]
        alternate = entries["masked" if label == "complete" else "complete"]["checkpoint"]
        refusal(
            ValueError,
            "external checkpoint",
            lambda p=path, c=alternate: review_campaign(p, expected_checkpoint=c),
        )

    check(traces["complete"]["rows"][-1][0] is not None, "absent original measurement")
    traces["complete"]["rows"][-1][0] = None
    check(traces["complete"] == traces["masked"], "other observations changed")
    a, b = reports["complete"], reports["masked"]
    for field in ("campaign", "head", "accepted", "confirmation"):
        check(a[field] == b[field], field)
    check(a["stages"][:2] == b["stages"][:2], "changed common stages")
    x, y = a["stages"][2], b["stages"][2]
    check(
        x["enrollment"] == y["enrollment"] and x["attempts"][:5] == y["attempts"][:5],
        "changed common assignments",
    )
    check(
        x["attempts"][5]["start"] == y["attempts"][5]["start"]
        and x["trials"][5]["status"] == "complete"
        and y["trials"][5]["status"] == "missing",
        "wrong fork",
    )
    lost, retry = a["stages"][1]["attempts"][1:3]
    death = control["death"]
    check(
        lost["status"] == "interrupted"
        and lost["start"] == death["pending"]
        and death["returncode"] == -9
        and death["post_reset_steps"] == 125
        and retry["execution"] == "repeat_after_loss",
        "lost attempt",
    )
    counts = [sum(len(s["attempts"]) for s in r["stages"]) for r in (a, b)]
    check(counts == [25, 25], "missing attempts")
    shared = sum(len(s["attempts"]) for s in a["stages"][:2]) + 5
    return {
        "control": pin,
        "accepted_parent": a["head"],
        "common_attempts": shared,
        "attempts_per_history": counts,
        "actual_attempts": sum(counts) - shared,
        "third_stage": [x["status"], y["status"]],
        "both_crossed_pins_refused": True,
        "confirmation_in_both": a["confirmation"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--execute", action="store_true")
    mode.add_argument("--sha256")
    args = parser.parse_args()
    if args.execute:
        print("control", exercise(args.folder))
    else:
        result = review(args.folder, args.sha256)
        check(
            not {"mujoco", "nisayon.engine.succession", "run"}.intersection(sys.modules),
            "unexpected producer import",
        )
        print(json.dumps(result, indent=2))
