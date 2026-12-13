"""Frozen design and episode identities for an exposed study. Contains no decisions."""

from pathlib import Path

from contract import PLAN, read

from nisayon.engine.io import digest
from nisayon.qualification import monitoring_audit_panel

HERE = Path(__file__).resolve().parent
ORDERS = "17539156a603e1b598105af6a69e9ef8a2516358e80d37470a838752a426bb20"
PROTOCOL = "623dfb6462baa4e3024dd456e638def628f0b73ce647a2024c95cbe316312be5"
METHOD = {
    "full": "fixed",
    "dependency": "curtailed",
    "sdk_fixed": "fixed",
    "sdk_sequential": "sequential",
    "native_sequential": "sequential",
}


def study():
    return read(HERE / "protocol.json", pin=PROTOCOL)


def design(case):
    _, config, r, _, control = case
    reference = "clean" if control == "strict_sentinel" else control
    basis = {"protocol": PROTOCOL, "reference": reference}
    bindings = {
        "population_sha256": digest([PROTOCOL, config, r]),
        "policy_sha256": digest(["authored", config]),
        "runtime_sha256": digest("stateless integer calculation v1"),
        "evaluator_sha256": digest("illustrative monitor accepts all assigned inspections"),
        "input_protocol_sha256": PROTOCOL,
        "reference_protocol_sha256": digest(basis),
    }
    frame = []
    for i in range(40):
        key = f"episode-{i:02}"
        session = f"setup-{i % 4}"
        raw = [key, session, config, 40 if i < r else 30]
        frame.append(
            {
                "episode_id": key,
                "session_id": session,
                "task_id": "inspection",
                "decision": "accepted",
                "execution_sha256": digest(raw),
                "judge_input_sha256": digest(["monitor", raw]),
            }
        )
    return frame, bindings


def assignment(case, method, orders, implementation):
    """Reconstruct the exact SDK draw schedule without sampling a second time."""
    _, config, r, speed, control = case
    frame, bindings = design(case)
    draws = orders[bindings["population_sha256"]]
    remaining = list(frame)
    selected = []
    for draw in draws:
        row = remaining.pop(draw)
        selected.append(
            {
                "episode_id": row["episode_id"],
                "stratum": "accepted",
                "inclusion_probability": {"numerator": 1, "denominator": 1, "value": 1.0},
            }
        )
    audit = {
        "schema": "nisayon.qualification.monitoring_audit.v1",
        "sampling_unit": "episode",
        "bindings": bindings,
        "frame": frame,
        "sample_sizes": {"accepted": 40, "rejected": 0, "abstained": 0, "unanswered": 0},
        "confidence": 0.95,
        "draws": {"accepted": draws, "rejected": [], "abstained": [], "unanswered": []},
        "selected": selected,
    }
    audit["sha256"] = digest(audit)
    monitoring_audit_panel(audit)
    errors = None if control == "unspecified" else int(control == "one_wrong")
    plan = {
        "schema": PLAN,
        "implementation_sha256": implementation,
        "audit": audit,
        "rule": {
            "method": method,
            "maximum_failures": 8,
            "max_errors": errors,
            "error_basis_sha256": None if errors is None else bindings["reference_protocol_sha256"],
        },
    }
    return {
        "population": plan,
        "display": {"units": "mm" if case[0] == "unrelated" else "um"},
        "runtime": {"config": config, "r": r, "stateless": True},
        "reference": "clean" if control == "strict_sentinel" else control,
        "sentinel": {"base_speed": speed, "config": config},
        "scoring": {"sentinel_limit_um": 1200 if control == "strict_sentinel" else 1400},
    }
