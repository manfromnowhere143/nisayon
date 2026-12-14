"""Pin the B assignment and run its equal-budget controls on the same resets."""

import argparse
from pathlib import Path

from nisayon.engine.action_regions import _vector
from nisayon.engine.io import decode_json, digest, file_digest, write_json

from . import panels
from .panels import HERE, ROOT, lp

B = HERE / "B"
CHALLENGE = "dd576ac4466cff0107a591809745e446077f147d9d691c4ebb37942a12a6c546"


class Quota:
    """Send at block entry. Take exactly one hold among the next three calls."""

    def __init__(self, threshold, omit=None):
        if (omit is not None and omit not in (2, 3, 4)) or (omit is None) == (threshold is None):
            raise ValueError("expected a periodic omission or a threshold")
        self.threshold, self.omit = threshold, omit
        self.calls = 0
        self.held = False
        self.last = None

    def step(self, proposal):
        v = _vector(proposal)
        phase = 1 + self.calls % 4
        self.calls += 1
        if phase == 1:
            self.held = False
        elif not self.held:
            if self.omit is not None:
                hold = phase == self.omit
            else:
                delta = max(abs(a - b) for a, b in zip(v, self.last, strict=True))
                hold = phase == 4 or delta <= self.threshold
            if hold:
                self.held = True
                return False, list(self.last)
        self.last = v
        return True, list(v)


def _run(executor, seed, mode, rule, t):
    omit = int(mode[-1]) if mode.startswith("omit") else None
    return panels._adaptive(executor, seed, rule, lambda d: Quota(d, omit), t)


def _expect():
    b = decode_json(panels.enrollment("B").read_bytes())
    plan, rules = panels.fixed("B", b["original_context"])
    if digest({k: b[k] for k in plan}) != digest(plan):
        raise ValueError("B differs from the predeclared fit")
    if file_digest(HERE / "CHALLENGE.md") != CHALLENGE:
        raise ValueError("budget amendment changed")
    rule = dict(
        selector=plan["arms"]["robust"],
        menu=list(lp.MENU),
        protocol=lp.PLAN,
        training=plan["primary_sha256"],
        implementation=plan["policy_code"],
    )
    seeds = lp.seeds("B")
    arms = {
        "omit2": None,
        "omit3": None,
        "omit4": None,
        **dict(zip(lp.FIXED, lp.MENU, strict=True)),
        "robust": rule["selector"],
    }
    supplementary = dict(
        id="lift-sender-B-budget",
        protocol_sha256=CHALLENGE,
        primary_sha256=file_digest(panels.enrollment("B")),
        writer_sha256=file_digest(Path(__file__)),
        original_context=plan["original_context"],
        condition_seeds={"transfer": seeds},
        arms=arms,
        order=list(arms),
    )
    return {"seeds.json": seeds, "rule.json": rule, "budget.json": supplementary}, rules


def _manifest():
    engine = ROOT / "src/nisayon/engine"
    paths = [
        ROOT / "uv.lock",
        HERE / "DESIGN.md",
        HERE / "CHALLENGE.md",
        HERE / "A.nisayon.zip",
        *(B / p for p in ("seeds.json", "rule.json", "frozen-suite.json", "budget.json")),
        *(
            Path(__file__).parent / f"{f}.py"
            for f in ("locked", "panels", "native", "transfer", "run")
        ),
        *(
            engine / f"{f}.py"
            for f in (
                "action_regions",
                "lift",
                "reading_policy",
                "lift_panels",
                "lift_regions",
                "lift_receipts",
                "conditions",
                "declarations",
                "io",
            )
        ),
    ]
    return {p.resolve().relative_to(ROOT).as_posix(): file_digest(p) for p in paths}


def seal():
    objects, _ = _expect()
    for name, v in objects.items():
        write_json(B / name, v)
    write_json(B / "lock.json", _manifest())
    print(file_digest(B / "lock.json"))


def verify(expected):
    lock = B / "lock.json"
    if not expected or file_digest(lock) != expected:
        raise ValueError("require externally retained B lock digest")
    if decode_json(lock.read_bytes()) != _manifest():
        raise ValueError("B inputs differ from lock")
    objects, rules = _expect()
    for key, value in objects.items():
        if digest(value) != digest(decode_json((B / key).read_bytes())):
            raise ValueError("rule, seeds or budget differ from enrollment")
    return objects["budget.json"], rules["robust"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("seal", "check", "controls"))
    p.add_argument("--sha256")
    p.add_argument("--folder", type=Path)
    p.add_argument("--assets", type=Path)
    args = p.parse_args()
    if args.mode == "seal":
        seal()
        return
    plan, rule = verify(args.sha256)
    if args.mode == "controls":
        if not args.folder or not args.assets:
            p.error("require new output folder and assets")
        folder = args.folder.resolve()
        folder.mkdir(parents=True)
        panels.collect(
            folder, args.assets, B / "budget.json", plan, {"robust": rule}, True, budget=_run
        )
    print("verified", args.sha256)


if __name__ == "__main__":
    main()
