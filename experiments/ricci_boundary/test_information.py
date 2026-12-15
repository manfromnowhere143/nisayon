"""Finite checks use no simulator, solver or timing records."""

from copy import deepcopy
from itertools import combinations, product

import pytest

from .advice import PAIRS, families, solve, synthesize
from .bounds import possible, screen
from .certificate import clock, compatible, paths, verify
from .messages import Decoder, design
from .protocol import ORDER, RULES, policy


def test_enrollment():
    assert len(ORDER) == len(set(ORDER)) == 44
    for a, b in zip(ORDER[::2], ORDER[1::2], strict=True):
        assert a[:-1] == b[:-1] and {a[-1], b[-1]} == {0, 1}
    for c, r, forecast, load in product(("B30", "B41", "A41", "clear"), RULES, ("B",), (0, 1)):
        assert (c, r, forecast, load) in ORDER
    assert len(design()) == 12


def test_predictions_cannot_read_the_current_hold():
    for _c, r, forecast, _ in ORDER:
        if forecast == "B" and r == "skip":
            assert policy(r, forecast) == (False, {225, 227, 229, 230})
    assert policy("skip", "A") == (False, {226, 227, 229, 230})
    assert policy("protect_pending", "B") == (True, {225, 227})
    with pytest.raises(ValueError):
        policy("immediate", "unknown")


def test_expiration_and_release_have_different_equalities():
    # A slow 225 finishing exactly at 227 frees immediate dispatch of 227,
    # but a pending 226 would have zero budget at the same instant.
    fast = {227, 230}
    assert possible({225, 227, 230}, fast, 40_000_000, False)
    assert not possible({225, 227, 230}, fast, 40_000_001, False)
    assert possible({225, 227, 230}, fast, 40_000_001, True)
    assert not possible({225, 226, 227, 230}, fast, 40_000_000, True)
    for k, v in screen().items():
        assert (v["start"] == 0) == k.startswith("B")
        assert (v["omit"] == 0) == k.startswith("A")


@pytest.mark.parametrize("queued", [False, True])
def test_every_belief_against_jointly_realizable_clock_paths(queued):
    # Exhaustively match observation histories, independently of the tree recursion.
    cert = solve(queued)
    choices = {p: list(paths(p, queued)) for p in PAIRS}
    assert verify(cert) == (22 if queued else 6)
    assert cert["bits"] == (2 if queued else 3)
    assert len(cert["packing"]) == (4 if queued else 6)
    assert set(cert["viable"]) == {p for p in PAIRS if choices[p]}
    for pairs in families(cert["viable"]):
        exists = any(
            all(compatible(a, b) for a, b in combinations(logs, 2))
            for logs in product(*(choices[p] for p in pairs))
        )
        assert (synthesize(pairs, queued) is not None) == exists


def test_reject_false_minimum_and_wrong_tree():
    cert = solve(True)
    changed = deepcopy(cert)
    changed["messages"][-1]["submit_after"].remove("")
    with pytest.raises(ValueError, match="endpoint"):
        verify(changed)
    changed = deepcopy(cert)
    changed["packing"] = [(225, 228), (227, 230)]
    with pytest.raises(ValueError, match="refuted"):
        verify(changed)


@pytest.mark.parametrize("pair", [(227, 228), (227, 230)])
def test_no_slack_at_the_advice_boundary(pair):
    table = solve(True)["messages"][-1]["submit_after"]
    assert clock(pair, True, table.__contains__) is not None
    assert clock(pair, True, table.__contains__, slow=45_000_001) is None
    assert clock(pair, True, table.__contains__, fast=15_000_001) is None


def test_three_worlds_share_one_real_first_decision():
    histories = []
    for pair in ((225, 228), (227, 228), (227, 230)):
        rule = Decoder(True, 3)
        assert rule.offer(225)
        for t in range(225, 231):
            rule.observe(t, t in pair)
        histories.append(rule.history)
    assert histories == ["+..+..", "-.++..", "-.+-.+"]


def test_unknown_order_cannot_advance_the_word():
    with pytest.raises(ValueError):
        Decoder(True, 3).observe(227, True)
