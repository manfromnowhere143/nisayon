"""Check retained identities and accounting; this does not reexecute LeRobot."""

from __future__ import annotations

import collections
import gzip
import hashlib
import json
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name: str) -> dict:
    return json.loads((ROOT / name).read_text())


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    identities = read("source-identities.json")
    for source in identities["source"]["files"]:
        require(
            sha(gzip.decompress((ROOT / source["archive"]).read_bytes())) == source["sha256"],
            "upstream source bytes changed: " + source["path"],
        )
    fixtures = {}
    for fixture in identities["fixtures"]:
        content = gzip.decompress(
            (ROOT / "source" / (fixture["name"] + "-manifest.json.gz")).read_bytes()
        )
        require(sha(content) == fixture["manifest_sha256"], "source manifest changed")
        manifest = json.loads(content)
        require(len(manifest["rows"]) == fixture["rows"], "source row count changed")
        fixtures[fixture["name"]] = fixture

    successful = {
        "dev-video-sequential": "dev-video-v2",
        "dev-video-candidate": "dev-video-v2",
        "dev-data-sequential": "dev-data",
        "dev-data-candidate": "dev-data",
        "confirm-video-sequential": "confirm-video",
        "confirm-video-candidate": "confirm-video",
        "confirm-data-sequential": "confirm-data",
        "confirm-data-candidate": "confirm-data",
        "torchcodec-dev-sequential": "dev-video-v2",
        "torchcodec-dev-candidate": "dev-video-v2",
        "torchcodec-confirm-sequential": "confirm-video",
        "torchcodec-confirm-candidate": "confirm-video",
    }
    candidate = read("candidate-freeze.json")
    require(
        sha((ROOT / "candidate.patch").read_bytes()) == candidate["patch_sha256"], "patch changed"
    )
    require(
        sha(gzip.decompress((ROOT / "source/candidate-converter.py.gz").read_bytes()))
        == candidate["converter_sha256"],
        "candidate source changed",
    )
    for name, fixture_name in successful.items():
        outcome = read(name + ".json")
        require(outcome["status"] == "supported", name + " failed")
        require(
            outcome["source_manifest_sha256"] == fixtures[fixture_name]["manifest_sha256"],
            name + " source mismatch",
        )
        consumer = outcome["consumer"]
        require(
            not consumer["issues"] and consumer["rows_read"] == fixtures[fixture_name]["rows"],
            name + " incomplete or incorrect",
        )
        if name.endswith("candidate") and not name.startswith("torchcodec"):
            require(
                outcome["converter_sha256"] == candidate["converter_sha256"],
                name + " candidate mismatch",
            )
    for name, exception in (
        ("dev-video-original", "IndexError"),
        ("dev-video-worker-only", "KeyError"),
    ):
        outcome = read(name + ".json")
        require(
            outcome["status"] == "failed" and outcome["exception"] == exception,
            name + " did not retain its failure",
        )
    for name, expected in (
        (
            "dev-data-sharded",
            {"action_history": 303, "action_padding": 303, "native_read_error": 1},
        ),
        ("dev-video-worker-path", {"video_identity": 8, "native_read_error": 9}),
        ("torchcodec-worker-path", {"video_identity": 8, "native_read_error": 9}),
    ):
        outcome = read(name + ".json")
        require(outcome["status"] == "failed", name + " false acceptance")
        require(
            dict(collections.Counter(x["kind"] for x in outcome["consumer"]["issues"])) == expected,
            name + " failure accounting changed",
        )
    for name, expected in (
        ("posted-tests", (3, 0, 0)),
        ("original-regressions", (7, 4, 0)),
        ("candidate-tests", (7, 0, 0)),
    ):
        suites = list(ET.parse(ROOT / (name + ".xml")).iter("testsuite"))
        actual = tuple(
            sum(int(s.get(k, "0")) for s in suites) for k in ("tests", "failures", "errors")
        )
        require(actual == expected, name + " JUnit totals changed")
        require(sum(int(s.get("skipped", "0")) for s in suites) == 0, name + " contains skips")
    controls = read("oracle-controls.json")
    require(
        controls["status"] == "supported" and len(controls["controls"]) == 3, "controls incomplete"
    )
    for control in controls["controls"]:
        require(control["detected_expected_substitutions"], "undetected substitution")
        require(control["frames_before"] == control["frames_after"], "control changed frame count")
        found = {x["index"] for x in control["consumer"]["issues"] if x["kind"] == "video_identity"}
        require(set(control["changed_indices"]).issubset(found), "control detection unsupported")
    runs = read("run-index.json")
    require(len(runs["runs"]) == 27, "command accounting changed")
    require(
        abs(sum(x["wall_seconds"] for x in runs["runs"]) - runs["total_command_seconds"]) < 1e-6,
        "cost accounting changed",
    )
    frozen = datetime.fromisoformat(candidate["frozen_at"])
    for run in runs["runs"]:
        if "confirmation" in run["label"] and run["label"].endswith("-build"):
            require(
                datetime.fromisoformat(run["started_at"]) > frozen,
                "confirmation preceded candidate freeze",
            )
    for name, digest in read("reader-extension.json")["files"].items():
        require(sha((ROOT / name).read_bytes()) == digest, "published harness changed")
    print(
        json.dumps(
            {
                "status": "retained records consistent",
                "positive_consumer_records": len(successful),
                "native_commands": len(runs["runs"]),
                "scope": "integrity and accounting, not execution or physical truth",
            }
        )
    )


if __name__ == "__main__":
    main()
