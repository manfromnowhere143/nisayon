from collections import Counter
from hashlib import sha256

import pytest

from . import archive, sharing
from .compare import verify
from .diagnose import MS


def test_between_files():
    assert archive.more("budget", 2, 14 * MS - 1)
    assert not archive.more("budget", 2, 14 * MS)
    assert archive.more("fixed", 7, 25 * MS)
    assert not archive.more("fixed", 8, 0)
    assert archive.more("batch", 99, 90 * MS)


def test_no_skips_when_late_and_no_early_access():
    item = (b"data", sha256(b"data").hexdigest())
    queue = archive.Archive("budget", 4, (item, item))
    queue.advance(3, 0)
    assert queue.entries == []
    queue.advance(5, 0)
    assert [r[0] for r in queue.entries] == [5]
    queue.advance(6, 0)
    assert [r[0] for r in queue.entries] == [5, 6]
    corrupt = archive.Archive("batch", 0, [(b"bad", item[1])])
    with pytest.raises(ValueError, match="corruption"):
        corrupt.advance(0, 0)


def test_work_inside_recorded_feedback_window():
    p = {
        "worker_total_ns": 4,
        "drained_cpu_ns": 6,
        "preload_ns": 1,
        "record": {"origin": 10, "events": [{"job": None}, {"job": {"free": 40 * MS}}]},
        "archive": [[1, 21 * MS, 35 * MS, MS, "a"]],
        "jobs": [[{"tick": 1}, {"treated": 21 * MS}, None]],
    }
    spec = {"rule": "budget", "arrival": 0}
    result = verify(p, spec, ["a", "b"])
    assert result["files"] == 1 and result["archive_ok"] is False
    with pytest.raises(ValueError, match="wrong job or digest"):
        verify(p, spec, ["b"])
    with pytest.raises(ValueError, match="missing archive"):
        verify(p, dict(spec, rule="fixed"), ["a", "b"])
    p["archive"][0][2] = 41 * MS
    with pytest.raises(ValueError, match="reversed"):
        verify(p, spec, ["a"])


def panel():
    rows = []
    for i, (_, arrival, order) in enumerate(sharing.BLOCKS):
        for pos in order:
            task = pos != 0 or arrival is None
            rows.append(
                dict(
                    rule=archive.RULES[pos],
                    task=task,
                    joint=task,
                    archive_ok=True,
                    prefix=str(i) if arrival else None,
                    measured={"outcome": "supported" if task else "unresolved", "violations": {}},
                )
            )
    return rows


def test_balanced_tie_goes_to_fixed():
    rows = panel()
    for i in range(3):
        assert sorted(Counter(r["rule"] for r in rows[i::3]).values()) == [2, 2, 2]
    assert sharing.decide(rows)["further_testing"] == "fixed"
    for row in rows:
        if row["rule"] == "batch":
            row["prefix"] = None
    assert sharing.decide(rows)["further_testing"] is None


def test_archive_deadline_and_ordinary_regression_count():
    rows = panel()
    rows[3].update(archive_ok=False, joint=False)
    assert sharing.decide(rows)["further_testing"] == "budget"
    rows[2].update(task=False, joint=False)
    assert sharing.decide(rows)["further_testing"] is None
