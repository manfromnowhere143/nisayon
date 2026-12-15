"""Coverage of the installed surface and provenance of the bundled inputs."""

import argparse
import gzip
import json
import os
import re
import subprocess
import sys
import tomllib
from importlib import import_module, metadata
from pathlib import Path
from types import SimpleNamespace

import pytest

from nisayon import __version__, cli, evaluation, lab, qualification, review
from nisayon.evaluation import __main__ as evaluator
from nisayon.review import _cli, _studies

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src/nisayon/review/studies"


def invoke(cwd, *args):
    return subprocess.run(
        [sys.executable, "-S", "-m", "nisayon.cli", *args],
        cwd=cwd,
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_public_sdk_names_are_exact_and_resolve():
    using = {entry["name"] for entry in review.catalog(kind="sdk")}
    for package in (qualification, review, lab, evaluation):
        prefix = package.__name__ + "."
        assert {n.removeprefix(prefix) for n in using if n.startswith(prefix)} == set(
            package.__all__
        )
    for qualified in using:
        package, name = qualified.rsplit(".", 1)
        assert hasattr(import_module(package), name)


def subcommands(parser):
    (sub,) = (
        action for action in parser._actions if isinstance(action, argparse._SubParsersAction)
    )
    return sub.choices.keys()


def test_commands_match_live_parsers_and_public_modules():
    commands = {row["command"] for row in review.catalog()}
    for sub in subcommands(evaluator.parser()):
        assert any(c.startswith(f"python -m nisayon.evaluation {sub} ") for c in commands)
    for sub in subcommands(cli.parser()):
        assert any(c.startswith(f"nisayon {sub} ") for c in commands)
    for module in (ROOT / "src/nisayon/engine").glob("*.py"):
        if 'if __name__ == "__main__"' in module.read_text():
            assert f"python -m nisayon.engine.{module.stem} --help" in commands
    assert all(
        any(c.startswith(f"python -m nisayon.lab {key}") for c in commands)
        for key in ("capabilities", "validate", "run", "inspect", "serve")
    )
    assert all(
        any(f"-m nisayon.instrumentation --kind {key} " in c for c in commands)
        for key in ("rtde", "planar", "hold", "repeatability")
    )


def test_source_inventory_and_scope():
    rows = review.catalog()
    assert len({row["name"] for row in rows}) == len(rows)
    assert all((ROOT / row["guide"]).is_file() for row in rows)
    assert {
        f.relative_to(ROOT).as_posix()
        for f in (ROOT / "examples/qualification").glob("*/README.md")
    } <= {row["guide"] for row in rows}
    snapshot = review.catalog(kind="research")
    assert len(snapshot) == 153
    assert review.catalog("N123")[0]["guide"] == "experiments/ricci_deadline/README.md"
    for row in snapshot:
        assert row["access"] == "source"
        assert re.fullmatch(
            r"https://github.com/manfromnowhere143/nisayon/blob/[0-9a-f]{40}/"
            + re.escape(row["guide"]),
            row["command"],
        )
        assert row["guide"].startswith(("docs/", "experiments/"))
    assert {r["access"] for r in review.catalog("Ricci")} == {"base", "source", "web"}
    assert {r["access"] for r in review.catalog("Thing")} == {"web"}
    assert review.catalog("n119")[0]["guide"] == "experiments/ricci_research/README.md"
    assert review.catalog("N117 paired resets")
    assert review.catalog("LongWAM")
    assert review.catalog("rate")[0]["name"] != "clamp"
    assert not review.catalog("Ricci", kind="sdk")
    assert not review.catalog("no-such-research")
    assert all(review.catalog(f"N{i}") for i in range(108, 123))
    for attr in ("kind", "access"):
        with pytest.raises(ValueError):
            review.catalog(**{attr: "unknown"})


def test_cli_and_python_share_one_contract(tmp_path):
    (tmp_path / "nisayon.json").write_text("{}")
    result = invoke(tmp_path, "discover", "--json")
    assert result.returncode == 0
    assert json.loads(result.stdout) == review.discover()
    assert all(set(row) == set(review.Entry.__annotations__) for row in review.discover())
    result = invoke(
        tmp_path, "discover", "--details", "--json", "--kind", "study", "--access", "base", "LIFT"
    )
    assert result.returncode == 0 and not result.stderr
    assert json.loads(result.stdout) == review.catalog("LIFT", kind="study", access="base")
    assert not json.loads(invoke(tmp_path, "discover", "--json", "no-such-research").stdout)
    assert invoke(tmp_path, "discover", "--access", "bogus").returncode == 2


@pytest.mark.parametrize(
    "name,decision", [("lift", "reject"), ("hold", "unresolved"), ("ricci", "keep_default")]
)
def test_studies_without_checkout_or_site_packages(tmp_path, name, decision):
    r = invoke(tmp_path, "study", name, "--json")
    assert r.returncode == 0 and not r.stderr
    report = json.loads(r.stdout)
    assert report == review.study(name)
    assert report["decision"] == decision and report["deployment"] == "unresolved"
    assert report["version"] == __version__ and report["schema"] == "nisayon.study.v1"
    assert not list(tmp_path.iterdir())


def test_lift_pairs_match_archived_lines_in_recorded_order():
    base = ROOT / "docs/reviews/verification-2026-12-15"
    frame = json.loads((base / "frame.json").read_bytes())
    with gzip.open(base / "development/rows.jsonl.gz") as rows:
        pairs = {
            (row["block"], row["case"]): line
            for line in rows
            if (row := json.loads(line))["case"] in {"base", "normalization-1"}
        }
    assert len(pairs) == 240
    assert (DATA / "lift.jsonl").read_bytes() == b"".join(
        pairs[i, arm] for i in frame["order"] for arm in ("base", "normalization-1")
    )
    case = next(x for x in frame["cases"] if x["case"] == "normalization-1")
    report = review.study("lift")
    assert report["decision"] == case["truth"]
    for key in ("reference", "candidate", "required"):
        assert report["details"][key] == case[key]
    assert report["details"]["early_loss_blocks"] == [100, 83, 55, 36, 37, 41, 84]


def test_readings_and_ricci_outcomes_are_bound_to_the_public_reports():
    assert (DATA / "hold.json").read_bytes() == (
        ROOT / "docs/reviews/hold-2026-12-15/capture.json"
    ).read_bytes()
    peak = review.study("hold")["details"]["peak"]
    assert [peak[k] for k in ("minimum", "maximum")] == [
        {"numerator": n, "denominator": 1} for n in (30, 55)
    ]
    assert (DATA / "ricci.json").read_bytes() == (
        ROOT / "experiments/ricci_state/evidence/report.json"
    ).read_bytes()
    details = review.study("ricci")["details"]
    assert len(details["unresolved"]) == 8
    assert details["completions"] == {
        "measured": dict(A=7, B=9, C=8, D=9, E=9),
        "controlled": dict.fromkeys("ABCDE", 10),
    }
    assert details["recorded_further_testing"] is None


def test_bad_name_and_corruption_fail_closed(tmp_path, monkeypatch):
    r = invoke(tmp_path, "study", "../hold", "--json")
    assert r.returncode == 2 and not r.stdout
    assert json.loads(r.stderr)["kind"] == "invalid_input"
    monkeypatch.setattr(_studies, "files", lambda _: tmp_path)
    folder = tmp_path / "studies"
    folder.mkdir()
    for name, spec in _studies.STUDIES.items():
        for missing in (True, False):
            if not missing:
                (folder / spec.file).write_bytes((DATA / spec.file).read_bytes() + b" ")
            with pytest.raises(review.ReviewError) as err:
                review.study(name)
            assert err.value.kind == "invalid_evidence"


def test_installed_doctor_validates_dispatchers_without_importing_targets(monkeypatch):
    bindings = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["scripts"]
    entries = [
        metadata.EntryPoint(name=k, value=v, group="console_scripts") for k, v in bindings.items()
    ]
    dist = SimpleNamespace(entry_points=entries, version=__version__, requires=["mcp==2.2.0"])
    monkeypatch.setattr(metadata, "distribution", lambda name: dist)
    monkeypatch.setattr(metadata, "version", lambda name: "2.2.0")
    assert _cli.installed()["ok"]
    entries.append(entries[0])
    assert not _cli.installed()["ok"]
    entries.pop()
    entries[0] = metadata.EntryPoint(name="nisayon", value="old:main", group="console_scripts")
    assert _cli.installed()["entry_point_mismatches"] == ["nisayon"]
    assert not _cli.installed()["ok"]
