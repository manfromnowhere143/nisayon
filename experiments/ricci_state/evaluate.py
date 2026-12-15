"""Full evidence requires recomputation under both recorded and assigned delivery."""

from nisayon.engine.contact_review import validate_bindings
from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import decode_json, digest

from ..ricci_timing.loss import history
from ..ricci_timing.review import checked
from .audit import audit, follows_plan
from .study import CONDITIONS, COUNT, WIDTH, check_design, decide, treatment


def inspect_trial(packet, spec, replay):
    measured, lost = audit(packet, spec)
    record = packet["record"]
    events = record["events"]
    output = {
        "measured": measured,
        "losses": lost,
        "controlled": None,
        "as_planned": follows_plan(spec, len(events), lost),
    }
    if replay:
        from .trial import controlled

        rerun, score, jobs = controlled(spec, packet)
        same(rerun["initial"], record["initial"], "changed startup torque")
        same(score, measured, "replay changed task assessment")
        if not output["as_planned"]:
            rerun, score, jobs = controlled(spec)
        output.update(
            controlled=score,
            fixed_history=digest(history(rerun["events"])),
            fixed_jobs=digest(jobs),
        )
    return output


def review(folder, index_pin, replay=False):
    index = checked(folder / "index.json", index_pin)
    plan = index["plan"]
    check_design(plan)
    validate_bindings(plan["native"])
    same(decode_json((folder / "plan.json").read_bytes()), plan, "wrong enrollment")
    require(len(index["trials"]) == COUNT, "missing trials")
    require(not list(folder.glob("*.failure.json")), "failed enrollment")
    live = [{} for _ in CONDITIONS]
    fixed = [{} for _ in CONDITIONS]
    trials = []
    resets = {}
    for i, expected in enumerate(index["trials"]):
        spec = treatment(plan, i)
        same(decode_json((folder / f"{i:02}.start.json").read_bytes()), spec, "wrong trial start")
        packet = checked(folder / f"{i:02}.json.gz", expected)
        result = inspect_trial(packet, spec, replay)
        record = packet["record"]
        reset = [
            record["initial"],
            record["trace"]["hashes"]["initial"],
            record["events"][1]["sensor"],
        ]
        block, arm = i // WIDTH, spec["arm"]
        same(reset, resets.setdefault(block, reset), "unpaired reset")
        trials.append(result)
        live[block][arm] = result["measured"]
        fixed[block][arm] = result["controlled"]
    if replay:
        for offset in range(0, COUNT, WIDTH):
            block = {treatment(plan, i)["arm"]: trials[i] for i in range(offset, offset + WIDTH)}
            for name in ("fixed_history", "fixed_jobs"):
                same(
                    block["A"][name], block["B"][name], "no-op feedback changed controlled history"
                )
                if not treatment(plan, offset)["holds"]:
                    for arm in ("C", "D"):
                        same(block["B"][name], block[arm][name], "intervention without rejection")
    return {"trials": trials, "decision": decide(live, fixed) if replay else None}
