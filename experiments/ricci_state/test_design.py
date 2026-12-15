from collections import Counter
from copy import deepcopy
from itertools import pairwise

import pytest

from ..ricci_timing.review import checked
from .audit import audit
from .pins import PILOT
from .protocol import ARMS
from .study import CONDITIONS, HERE, check_design, decide, order, sources


def test_balanced_orders():
    panel = [order(i) for i in range(len(CONDITIONS))]
    for row in panel:
        assert set(row) == set(ARMS)
    for column in zip(*panel, strict=True):
        assert Counter(column) == dict.fromkeys(ARMS, 2)
    assert Counter(pair for row in panel for pair in pairwise(row)) == {
        (a, b): 2 for a in ARMS for b in ARMS if a != b
    }


def test_exclusions():
    for exposed in (3785845827, 4097732583):
        with pytest.raises(ValueError, match="exposed"):
            check_design(
                {
                    "id": "a" * 64,
                    "seeds": [exposed] + [2**31 + i for i in range(9)],
                    "sources": sources(),
                }
            )


def test_simpler_policy_and_cost_reversal():
    base = [{a: {"outcome": "supported", "violations": {}} for a in ARMS} for _ in CONDITIONS]
    better = deepcopy(base)
    for i in (0, 2):
        for a in ("A", "B"):
            better[i][a]["outcome"] = "unresolved"
    assert decide(base, better)["further_testing"] is None
    assert decide(better, base)["further_testing"] is None
    assert decide(better, better)["further_testing"] == "E"
    for i in (0, 2):
        better[i]["E"]["outcome"] = "unresolved"
    assert decide(better, better)["further_testing"] == "D"
    better[3]["D"]["outcome"] = "unresolved"
    assert decide(better, better)["further_testing"] == "C"
    better[4]["C"]["violations"] = {"drift": 480}
    assert decide(better, better)["further_testing"] is None


@pytest.fixture(scope="module")
def pilot():
    path = HERE / "evidence/pilot.json.gz"
    return checked(path, PILOT)


def test_pilot(pilot):
    score, lost = audit(pilot, pilot["record"]["spec"])
    assert score["outcome"] == "supported"
    assert lost["deadline"] == [226, 229]
    assert lost["expired"] == [227, 230]
    assert lost["veto"] == [0, 328, 343, 344, 363, 365]


@pytest.mark.parametrize(
    "path,value",
    [
        (("jobs", 226, 2, "decision"), "veto"),
        (("jobs", 226, 0, "after"), None),
        (("jobs", 226, 1, "treated"), 0),
        (("jobs", 226, 0, "reasons"), ["infeasible"]),
        (("record", "events", 229, "applied"), "a" * 64),
        (("record", "events", 226, "issued", "accept"), True),
        (("taken", 227), 0),
        (("record", "events", 228, "job", "ready"), 0),
    ],
)
def test_reject_corruption(pilot, path, value):
    row = packet = deepcopy(pilot)
    for key in path[:-1]:
        row = row[key]
    row[path[-1]] = value
    with pytest.raises(ValueError):
        audit(packet, pilot["record"]["spec"])
