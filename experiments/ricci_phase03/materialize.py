"""Create frozen legacy/candidate producer copies without editing Brain 01."""

import argparse
import difflib
import hashlib
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POLICY_SHA256 = "ef9b1741e62891413e25549c78f932bb595f8164ed2743a19e24fcb6074abafa"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def candidate_policy(original: str) -> str:
    if hashlib.sha256(original.encode()).hexdigest() != POLICY_SHA256:
        raise ValueError("unreviewed Brain 01 policy source")
    old = """                self.task_time = now - self.phase_delay
                landing_search = 0.0
                if (
                    self.intent.kind == "lift_step_place"
                    and self.task_time >= 5.98
                    and not self.landing_confirmed
                ):
                    supported = self.filter.reliable[0] and observation.foot_wrench[0][2] > 20
                    self.landing_confirmations = self.landing_confirmations + 1 if supported else 0
                    if self.landing_confirmations >= 3:
                        self.landing_confirmed = True
                        self.controller.latch_left_contact(q)
                    else:
                        self.phase_delay = max(self.phase_delay, now - 5.98)
                        self.task_time = now - self.phase_delay
                        landing_search = min(0.04, 0.02 * self.phase_delay)
"""
    new = """                self.task_time = now - self.phase_delay
                landing_search = 0.0
                phase_sample = None
                if self.intent.kind == "lift_step_place":
                    if now != tick * 0.02:
                        raise ValueError("candidate requires pinned 50 Hz native clock")
                    phase_sample = self.phase_clock.update(
                        tick,
                        bool(self.filter.reliable[0] and observation.foot_wrench[0][2] > 20),
                        0 if modeled_elapsed_s is None else 1,
                    )
                    self.task_time = phase_sample.phase_s
                    self.phase_delay = phase_sample.wait_s
                    self.landing_confirmations = phase_sample.confirmations
                    self.landing_confirmed = phase_sample.confirmed
                    if phase_sample.latch_contact:
                        self.controller.latch_left_contact(q)
                    elif not phase_sample.confirmed:
                        landing_search = min(0.04, 0.02 * self.phase_delay)
"""
    changes = [
        (
            "from .interfaces import Command, TaskIntent, valid_packet\n",
            "from .interfaces import Command, TaskIntent, valid_packet\nfrom .phase_clock import LandingClock\n",
        ),
        (
            "        self.landing_confirmed = False\n",
            "        self.landing_confirmed = False\n        self.phase_clock = LandingClock()\n",
        ),
        (old, new),
        (
            '                estimate["landing_wait_s"] = self.phase_delay\n',
            """                estimate["landing_wait_s"] = self.phase_delay
                if phase_sample is not None:
                    estimate["phase_clock"] = {
                        "phase_tick": phase_sample.phase_tick,
                        "target_tick": phase_sample.target_tick,
                        "wait_ticks": phase_sample.wait_ticks,
                        "confirmations": phase_sample.confirmations,
                        "confirmed": phase_sample.confirmed,
                        "latch_contact": phase_sample.latch_contact,
                    }
""",
        ),
        (
            "                    self.task_time + command_time - now,\n",
            "                    self.task_time + command_time - now\n                    if phase_sample is None else phase_sample.target_s,\n",
        ),
    ]
    result = original
    for before, after in changes:
        if result.count(before) != 1:
            raise ValueError("phase intervention anchor must occur exactly once")
        result = result.replace(before, after)
    return result


def prepare(output: Path, assets: Path):
    if not (assets / "g1.xml").is_file():
        raise ValueError("retained reference assets required")
    original_dir = ROOT / "experiments/ricci_brain01"
    original = (original_dir / "ricci_brain/policy.py").read_text()
    candidate = candidate_policy(original)
    output.mkdir(parents=True, exist_ok=False)
    (output / "policy.patch").write_text(
        "".join(
            difflib.unified_diff(
                original.splitlines(keepends=True),
                candidate.splitlines(keepends=True),
                fromfile="legacy/policy.py",
                tofile="candidate/policy.py",
            )
        )
    )
    record = {"created_utc": datetime.now(UTC).isoformat(), "variants": {}}
    for variant in ("legacy", "candidate"):
        root = output / variant
        dest = root / "experiments/ricci_brain01"
        code = dest / "ricci_brain"
        code.mkdir(parents=True)
        for p in (original_dir / "ricci_brain").glob("*.py"):
            shutil.copyfile(p, code / p.name)
        for name in (
            "protocol.json",
            "reference.json",
            "uv.lock",
            "pyproject.toml",
            "campaign.json",
        ):
            shutil.copyfile(original_dir / name, dest / name)
        if variant == "candidate":
            (code / "policy.py").write_text(candidate)
            shutil.copyfile(Path(__file__).with_name("phase_clock.py"), code / "phase_clock.py")
        link = root / "artifacts/ricci-brain-01/menagerie/unitree_g1"
        link.parent.mkdir(parents=True)
        link.symlink_to(assets.resolve(), target_is_directory=True)
        protocol = json.loads((ROOT / "experiments/ricci_brain02/protocol.json").read_text())
        protocol.update(
            created_utc=record["created_utc"],
            question="Phase/landing source correction alone; all exposed RB-02 cases retained.",
            baseline="Legacy Brain 01 versus candidate discrete landing semantics; no promotion.",
            treatment=variant,
        )
        # Retain the existing bounded runner and episode format. This additional
        # record binds every executed producer byte, not an ambiguous branch name.
        protocol["producer_files"] = {
            str(p.relative_to(dest)): digest(p) for p in sorted(dest.rglob("*")) if p.is_file()
        }
        protocol["contract_sha256"] = digest(Path(__file__).with_name("CONTRACT.md"))
        protocol_path = output / f"{variant}-protocol.json"
        protocol_path.write_text(json.dumps(protocol, indent=2) + "\n")
        record["variants"][variant] = {
            "protocol_sha256": digest(protocol_path),
            "producer_files": protocol["producer_files"],
        }
    (output / "freeze.json").write_text(json.dumps(record, indent=2) + "\n")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.output.resolve(), args.assets), indent=2))
