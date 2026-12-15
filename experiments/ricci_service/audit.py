"""Check every shadow decision and retain every disagreement with prior selection."""

import json
from collections import Counter

from nisayon.engine.contact_rules import require, same

from .reader import STUDIES, differences, read
from .records import enrollment


def check(run):
    rows = run.rows
    unqualified = []
    count = Counter()
    for r in rows:
        if r.tick == 0:
            require(
                r.sensor.valid is None and r.shadow_choice == "no_qualified_command",
                "missing startup distinguished from a valid sample",
            )
            continue
        count[r.selection] += 1
        if r.shadow_choice == "no_qualified_command":
            require(
                r.selection == "backup" and r.backup.reason in ("late", "unknown"),
                "unexplained missing qualification",
            )
            unqualified.append([r.tick, r.backup.reason])
        else:
            same(r.shadow_choice, r.selection, "different candidate")
            x = r.proposal if r.proposal.eligible else r.backup
            same(
                [x.torque_nm, x.release_fixture],
                [r.issued_nm, r.release_fixture],
                "different historical action",
            )
    return dict(
        trial=run.identity.trial,
        outcome=run.outcome,
        ticks=len(rows),
        selected=dict(count),
        unqualified=unqualified,
    )


def report():
    groups = {}
    for name, args in STUDIES.items():
        _, entries = enrollment(name, *args)
        group = []
        for i in range(len(entries)):
            run = read(name, i, sensors="attested")
            group.append(check(run))
        groups[name] = group
    a, b, c = (read("N125", i) for i in (6, 7, 8))
    return dict(groups=groups, divergence={"06-07": differences(a, b), "06-08": differences(a, c)})


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
