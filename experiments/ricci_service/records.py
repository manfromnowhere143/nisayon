"""Use each published enrollment and receiver contract, including censored records."""

from pathlib import Path

from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import integer, pin, require, same
from nisayon.engine.io import decode_json, digest

from ..ricci_deadline.review import inspect
from ..ricci_recovery import panel, review
from ..ricci_recovery.pins import INDEX
from ..ricci_state import study
from ..ricci_state.audit import audit
from ..ricci_state.pins import PANEL
from ..ricci_timing.review import checked
from ..ricci_warning import audit as warning
from ..ricci_warning import live
from ..ricci_warning.pins import MEASURED

HERE = Path(__file__).parent
ARCHIVES = {
    "N122": (study.HERE / "evidence/panel", PANEL),
    "N124": (panel.HERE / "evidence/confirmation", INDEX),
    "N125": (live.DATA / "measured", MEASURED),
}


def enrollment(name, folder, expected):
    index = checked(folder / "index.json", pin(expected))
    plan = index["plan"]
    same(decode_json((folder / "plan.json").read_bytes()), plan, "plan changed")
    if name == "N122":
        study.check_design(plan)
        validate_bindings(plan["native"])
        specs = [study.treatment(plan, i) for i in range(study.COUNT)]
    elif name == "N124":
        panel.validate(plan)
        specs = panel.assignments(plan)
    elif name == "N125":
        live.validate(plan)
        specs = live.assignments(plan)
    elif name == "N126":
        from .protocol import assignments

        specs = assignments(plan)
    else:
        raise ValueError("unknown study")
    same(len(specs), len(index["trials"]), "incomplete study")
    require(not list(folder.glob("*.failure.json")), "interrupted acquisition")
    for ext in ("start.json", "json.gz"):
        same(
            sorted(p.name for p in folder.glob("*." + ext)),
            sorted(f"{i:02}.{ext}" for i in range(len(specs))),
            "trial coverage",
        )
    return plan, tuple(zip(specs, index["trials"], strict=True))


def load(name, trial, folder, expected):
    plan, entries = enrollment(name, folder, expected)
    spec, sha = entries[integer(trial, 0, len(entries) - 1)]
    same(decode_json((folder / f"{trial:02}.start.json").read_bytes()), spec, "wrong enrollment")
    same(spec["trial"], trial, "wrong trial")
    same(spec["plan"], digest(plan), "wrong plan")
    packet = checked(folder / f"{trial:02}.json.gz", pin(sha))
    if name == "N122":
        result, _ = audit(packet, spec)
    elif name == "N125":
        result = warning.trial(packet, spec, False)[0]["measured"]
    else:
        result = inspect(packet, spec, False)["measured"]
        review.details(packet, spec)
        if name == "N126":
            from .protocol import check_capture

            check_capture(packet, spec)
    return spec, packet, result, sha, plan
