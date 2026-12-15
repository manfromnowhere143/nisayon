"""Exercise the session against three exposed histories of the unchanged G1 experiment."""

import gzip
from inspect import signature
from pathlib import Path
from time import perf_counter

from ricci_brain import episode
from ricci_brain.interfaces import observation_from_dict
from ricci_brain.replay import replay

from experiments.ricci_brain02.inspection import project
from nisayon.engine.io import canonical_bytes, decode_json, digest, file_digest, write_json

from .session import Release, Reset, Session

SCENARIOS = ("nominal", "compound", "deadline")


def run_episode(directory: Path, scenario: str) -> str:
    """Generate new observations in the original simulator, with the original controller."""
    if scenario not in SCENARIOS:
        raise ValueError("unknown experiment")
    episode.run(directory, scenario=scenario, arm="candidate")
    return file_digest(directory / "manifest.json")


def compare_step(session: Session, row: dict) -> dict:
    """Stop at the first disagreement. Never feed an old suffix to a changed policy."""
    data = row["observation"]
    obs = None if data is None else observation_from_dict(data.copy())
    result = session.step(
        Release(session.pin, row["tick"], obs, round(row["admission_elapsed_s"] * 1e9))
    )
    expected = {
        k: row[k]
        for k in (
            "controller",
            "estimate",
            "guard",
            "belief",
            "decision_time_s",
            "action",
            "admission_elapsed_s",
        )
    }
    expected["controller"] = {
        k: v for k, v in expected["controller"].items() if k != "solve_wall_s"
    }
    expected["issued"] = row["command"]
    expected["scheduled_this_interval"] = row["applied_command"]
    for key, value in expected.items():
        if canonical_bytes(result[key]) != canonical_bytes(value):
            raise ValueError(f"policy divergence at release {row['tick']} in {key}")
    return result


def verify_episode(directory: Path, *, manifest_sha256: str, scenario: str):
    """Trusted local Brain 01 output only. Do not load untrusted native model binaries."""
    start = perf_counter()
    view = project(directory, manifest_sha256)
    config = decode_json((directory / "private-config.json").read_bytes())
    expected = signature(episode.run).bind(directory, scenario=scenario, arm="candidate")
    expected.apply_defaults()
    expected.arguments.pop("output")
    if scenario not in SCENARIOS or canonical_bytes(config) != canonical_bytes(expected.arguments):
        raise ValueError("wrong G1 assignment")
    manifest = decode_json((directory / "manifest.json").read_bytes())
    sources = {item["path"]: item["sha256"] for item in manifest["files"]}
    if any(sources.get("source/" + name) != pin for name, pin in episode.IMPORTED_SOURCES.items()):
        raise ValueError("episode source identity changed")
    physics = replay(directory)
    after_physics = perf_counter()
    session = Session(Reset(scenario))
    after_setup = perf_counter()
    lines = (directory / "policy.jsonl").read_bytes().splitlines()
    durations = []
    for line in lines:
        row = decode_json(line)
        t0 = perf_counter()
        compare_step(session, row)
        durations.append(perf_counter() - t0)
    if len(lines) != len(view["samples"]) or len(lines) != physics["commands"]:
        raise ValueError("incomplete policy review")
    packet = session.export()
    after_policy = perf_counter()
    recovered = Session.resume(packet, expected_pin=session.pin)
    if recovered.state() != session.state():
        raise ValueError("prefix reconstruction disagrees")
    after_resume = perf_counter()
    if file_digest(directory / "manifest.json") != manifest_sha256:
        raise ValueError("manifest changed")
    # Recheck channel pins at exit as well. The directory must stay quiescent.
    project(directory, manifest_sha256)
    result = decode_json((directory / "result.json").read_bytes())
    end = (
        "protective_continuation_exhausted"
        if session.state()["guard_repeats"] >= 3
        else "fall"
        if physics["evaluation"]["fall"]
        else "horizon"
    )
    if result["execution_end"] != end or (end == "horizon" and len(lines) != 650):
        raise ValueError("incorrect termination or incomplete horizon")
    return {
        "scenario": scenario,
        "manifest_sha256": manifest_sha256,
        "reset_sha256": digest(session.header),
        "prefix_sha256": session.pin,
        "terminal_state": session.state(),
        "execution_end": result["execution_end"],
        "reference_timing": result["timing"],
        "replay": physics,
        "compared_releases": len(lines),
        "reconstructed_releases": len(durations),
        "cost_s": {
            "inspection_and_physics": after_physics - start,
            "reset": after_setup - after_physics,
            "check_and_export": after_policy - after_setup,
            "resume": after_resume - after_policy,
            "compared_step_median": sorted(durations)[len(lines) // 2],
            "compared_step_max": max(durations),
            "total_review": perf_counter() - start,
        },
    }, packet


def run_cases(directory: Path):
    directory.mkdir(parents=True, exist_ok=False)
    summaries = []
    for scenario in SCENARIOS:
        source = directory / scenario
        pin = run_episode(source, scenario)
        summary, packet = verify_episode(source, manifest_sha256=pin, scenario=scenario)
        with (directory / f"{scenario}.json.gz").open("xb") as stream:
            stream.write(gzip.compress(packet, mtime=0))
        summaries.append(summary)
    write_json(directory / "g1.json", summaries)
    return summaries
