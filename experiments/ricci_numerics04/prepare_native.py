"""Freeze a conditional solver intervention without changing either old producer."""

import argparse
import difflib
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from experiments.ricci_brain02.evidence import sha256, write_json
from scipy import sparse

from .audit import checked_rows
from .numerical_solver import NumericalSolver
from .quality import Problem

PHASE_FREEZE = "d900f67aede65b8416678e702a5afa2221b6a26625c1e9d4d12181872df05452"


def bridge_control(problem):
    solver = NumericalSolver()
    solver.setup(
        P=sparse.csc_matrix(problem.P),
        q=problem.q,
        A=sparse.csc_matrix(problem.A),
        l=problem.lower,
        u=problem.upper,
        verbose=False,
        eps_abs=1e-5,
        eps_rel=1e-5,
        max_iter=2000,
        polishing=True,
    )
    if problem.warm_x.size:
        solver.warm_start(x=problem.warm_x)
    return solver.solve(raise_error=False)


def prepare(phase, benchmark, audit, output):
    if sha256(phase / "freeze.json") != PHASE_FREEZE:
        raise ValueError("original phase source identity differs")
    protocol, rows = checked_rows(benchmark)
    selected = [r for r in rows if r["method"] == "piqp_dense"]
    if (
        protocol["versions"]["piqp"] != "0.8.1"
        or len(selected) != 1692 * 3
        or not all(r["solver_success"] and r["quality"]["quality_pass"] for r in selected)
    ):
        raise ValueError("complete numerical gate not passed")
    report = json.loads(audit.read_text())
    if not any(
        b["protocol_sha256"] == sha256(benchmark / "protocol.json") for b in report["benchmarks"]
    ):
        raise ValueError("audit does not bind this benchmark")
    captures, inputs = {}, {}
    for record in protocol["captures"]:
        root = Path(record["path"])
        capture = json.loads((root / "capture.json").read_text())
        if capture["freeze_sha256"] != PHASE_FREEZE:
            raise ValueError("captured source differs")
        captures[capture["variant"]] = capture
        for matrix in capture["matrices"]:
            inputs[capture["variant"], matrix["case"], matrix["tick"]] = root / matrix["matrix"]
    matched = 0
    for row in selected:
        if row["repetition"] != 0:
            continue
        problem = Problem.load(inputs[row["variant"], row["case"], row["tick"]])
        result = bridge_control(problem)
        with np.load(benchmark / row["solution"], allow_pickle=False) as witness:
            if result.info.status_val != 1 or not np.array_equal(result.x, witness["x"]):
                raise ValueError("native bridge differs from audited solver")
        matched += 1
    output.mkdir(parents=True, exist_ok=False)
    original = json.loads((phase / "freeze.json").read_text())
    here = Path(__file__).parent
    freeze = {
        "materialized_utc": datetime.now(UTC).isoformat(),
        "materializer_source_sha256": sha256(Path(__file__)),
        "original_phase_freeze_sha256": PHASE_FREEZE,
        "numerical_audit_sha256": sha256(audit),
        "bridge_exact_problems": matched,
        "native_contract_sha256": sha256(here / "NATIVE_CONTRACT.md"),
        "variants": {},
    }
    for variant in ("legacy", "candidate"):
        old = phase / variant / "experiments/ricci_brain01"
        actual = {
            str(p.relative_to(old)): sha256(p)
            for p in old.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        }
        if actual != original["variants"][variant]["producer_files"]:
            raise ValueError("original producer changed")
        destination = output / variant / "experiments/ricci_brain01"
        shutil.copytree(old, destination, ignore=shutil.ignore_patterns("__pycache__"))
        control = destination / "ricci_brain/control.py"
        before = control.read_text()
        after = before
        for old_text, new_text in (
            (
                "import osqp\n",
                "from .numerical_solver import NumericalSetupError, NumericalSolver\n",
            ),
            ("solver = osqp.OSQP()", "solver = NumericalSolver()"),
            ("except osqp.OSQPException as error:", "except NumericalSetupError as error:"),
        ):
            if after.count(old_text) != 1:
                raise ValueError("unrecognized controller source")
            after = after.replace(old_text, new_text)
        control.write_text(after)
        (output / f"{variant}-control.patch").write_text(
            "".join(
                difflib.unified_diff(
                    before.splitlines(keepends=True),
                    after.splitlines(keepends=True),
                    fromfile="original/control.py",
                    tofile="piqp/control.py",
                )
            )
        )
        shutil.copyfile(
            here / "numerical_solver.py", destination / "ricci_brain/numerical_solver.py"
        )
        for name in ("pyproject.toml", "uv.lock"):
            shutil.copyfile(here / "native" / name, destination / name)
        assets = output / variant / "artifacts/ricci-brain-01/menagerie/unitree_g1"
        assets.parent.mkdir(parents=True)
        assets.symlink_to(
            (phase / variant / "artifacts/ricci-brain-01/menagerie/unitree_g1").resolve(),
            target_is_directory=True,
        )
        definition = json.loads((phase / f"{variant}-protocol.json").read_text())
        definition["template_created_utc"] = definition["created_utc"]
        definition.update(
            created_utc=freeze["materialized_utc"],
            question="QP solver intervention at fixed clock semantics; exposed development only.",
            treatment=f"{variant}-clock-piqp-0.8.1",
            contract_sha256=freeze["native_contract_sha256"],
        )
        definition["producer_files"] = {
            str(p.relative_to(destination)): sha256(p)
            for p in sorted(destination.rglob("*"))
            if p.is_file()
        }
        write_json(output / f"{variant}-protocol.json", definition)
        freeze["variants"][variant] = {
            "producer_files": definition["producer_files"],
            "protocol_sha256": sha256(output / f"{variant}-protocol.json"),
            "original_native_index_sha256": captures[variant]["anchor_sha256"],
        }
    shutil.copyfile(here / "NATIVE_CONTRACT.md", output / "NATIVE_CONTRACT.md")
    write_json(output / "freeze.json", freeze)
    return freeze


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", type=Path)
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = prepare(
        args.phase.resolve(), args.benchmark.resolve(), args.audit.resolve(), args.out.resolve()
    )
    print(
        json.dumps(
            {
                "bridge_exact_problems": result["bridge_exact_problems"],
                "freeze_sha256": sha256(args.out / "freeze.json"),
            }
        )
    )


if __name__ == "__main__":
    main()
