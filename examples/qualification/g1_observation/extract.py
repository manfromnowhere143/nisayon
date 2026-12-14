"""Make ordinary observation records from verified simulator samples, without using assignments as observations."""

from copy import deepcopy

from examples.qualification.g1_latch import review
from nisayon.engine.contact_rules import RULE, same
from nisayon.engine.io import canonical_bytes, decode_json, digest
from nisayon.instrumentation import drive
from nisayon.qualification.bundle import _read_bundle, _sha

from . import balance, plan

TIMES = tuple(plan.ORIGIN + (2 * i + 1) * 1_000_000 for i in range(1, 9))
REFERENCE = review.PINS["retry"]


def markers(width, rate=100000):
    return {
        "source_clock": "G1-development-333/observer",
        "target_clock": "G1-development-333/plant",
        "max_drift_ppb": rate,
        "jitter_ns": 0,
        "markers": [
            {
                "source_ns": t,
                "target_lower_ns": t - width,
                "target_upper_ns": t + width,
                "evidence_sha256": digest({"simulated_edge_ns": t, "reference": REFERENCE}),
            }
            for t in (plan.ORIGIN, plan.ORIGIN + 20_000_000)
        ],
    }


def source():
    path = review.FOLDER / "retry.nisayon.zip"
    report = review.read(path, REFERENCE)
    _, payload, actual = _read_bundle(path, schema=plan.previous.SCHEMA)
    same(actual, REFERENCE, "reference changed between reads")
    trials = report["trials"]
    base = trials[0]
    spec = report["plan"]
    binding = spec["bindings"]
    context = {
        "reset": base["hashes"]["initial"],
        "plant": digest(
            [
                binding["native"],
                spec["assignments"][0]["condition"],
                spec["assignments"][0]["recipe"],
            ]
        ),
        "command": base["application"]["control"],
        "controller": digest(binding),
        "continuation": digest([spec["parent"], spec["rule"], binding["service"]]),
        "solver": digest([binding["lock"], binding["piqp"], binding["native"]]),
        "integration": digest(["implicitfast", spec["step_ns"], spec["steps_per_interval"]]),
        "interval": plan.INTERVAL,
        "motor": plan.MOTOR,
        "evaluator": digest(RULE),
        "reference_packet": REFERENCE,
    }
    reference = None
    labels = []
    records = []
    for i, t in enumerate(trials):
        member = payload[f"evidence/{i:02}.result.json.gz"]
        data = decode_json(review._expand(member))
        # No intervention mask, task flag or later measurement is read to build a capture.
        window = data["window"]
        readings = [round(row[4][plan.MOTOR] * plan.PPM) for row in window]
        lost = [k for k, u in enumerate(readings) if u == 0]
        same(lost, t["application"]["lost"], "unexpected channel mapping")
        same(t["application"]["control"], context["command"], "different command")
        command = round(window[0][3][plan.MOTOR] * plan.PPM)
        if reference is None:
            reference = command
            key = drive.context_identity(context, plan.ORIGIN, plan.STEP, reference)
        same(reference, command, "reference axis changed")
        labels.append(
            {"lost": lost, "outcome": t["task"]["outcome"], "evidence_sha256": _sha(member)}
        )
        # N107 aggregates are retrospective derivations from checked force, not hardware counters.
        aggregates = [len(lost), sum(lost), sum(j * j for j in lost)]
        same(aggregates, t["application"]["moments"], "changed historical summary")
        records.append(
            {
                "origin": "simulation",
                "source_sha256": REFERENCE,
                "context_sha256": key,
                "channel": "joint_drive",
                "availability": "available",
                "clock_id": markers(0)["source_clock"],
                "timestamp": "sample_instant_ns",
                "unit": "uNm",
                "samples": [
                    {"at_ns": (row[0] + row[1]) // 2, "effort_uNm": v}
                    for row, v in zip(window[1:-1], readings[1:-1], strict=True)
                ],
                "moments": {
                    k: {"value": v, "source_sha256": REFERENCE, "assumption": "exact_loss_indices"}
                    for k, v in zip(drive.MOMENTS, aggregates, strict=True)
                },
            }
        )
    return {
        "schema": drive.SCHEMA,
        "context": context,
        "start_ns": plan.ORIGIN,
        "step_ns": plan.STEP,
        "powered_ends": True,
        "reference_uNm": reference,
        "tolerance_uNm": 1,
        "channel": "joint_drive",
        "between_samples": "constant_binary_per_slot",
        "clock": markers(0),
        "sample_ns": list(TIMES),
        "max_inversions": 0,
        "aggregates": "historical_exact",
        "labels": {"context_sha256": key, "rows": labels},
    }, records


def select(row, keep=(), *, historical=True):
    item = deepcopy(row)
    for j, s in enumerate(item["samples"], 1):
        if j not in keep:
            s["effort_uNm"] = None
    if not historical:
        item["moments"] = {}
    return item


def demo(spec, rows, control):
    success = select(rows[16], range(1, 9), historical=False)
    gap = select(rows[15])
    same(gap, select(rows[16]), "coarse records must be byte-identical")
    invalid = select(rows[15], [1])
    invalid["samples"][0]["effort_uNm"] = spec["reference_uNm"]
    invalid["origin"] = "synthetic"
    partial = deepcopy(success)
    partial["source_sha256"] = balance.PIN
    for k, row in enumerate(partial["samples"], 1):
        row["effort_uNm"] = control["trials"][1]["signals"]["direct_uNm"][k]
    return {
        "contract": spec,
        "captures": {
            "complete": success,
            "fall": select(rows[15], [2]),
            "ambiguous": gap,
            "invalid": invalid,
            "partial": partial,
            "missing": select(rows[0], historical=False),
        },
    }


def assess(spec, capture):
    a, b = canonical_bytes(spec), canonical_bytes(capture)
    return drive.assess(a, b, contract_sha256=_sha(a), capture_sha256=_sha(b))


if __name__ == "__main__":
    data = demo(*source(), balance.read(balance.FOLDER / "balance.nisayon.zip", balance.PIN))
    import sys

    sys.stdout.buffer.write(canonical_bytes(data) + b"\n")
