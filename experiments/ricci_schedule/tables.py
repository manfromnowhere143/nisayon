"""Build the compact paper trail from the same score used by the decision."""

import argparse
from pathlib import Path

from ..ricci_timing.review import checked
from .protocol import DATA


def render(record):
    decision = record["decision"]
    trials = record["trials"]
    lines = [
        "# Every start counts",
        "",
        "N128 · [Decision](README.md) · [Protocol](PLAN.md) · [Machine record](evidence/assessment.json) · [Reproduction](REPRODUCE.md)",
        "",
        "Pairs share a reset and challenge. The reference appears first. Trial numbers give execution order. Wins and losses describe the candidate. A tie at zero can include two stops. Matched means the histories agree through the assigned observation and already applied input. Reached requires both exposures.",
        "",
        "| Phase | Condition | Block | Trials | Matched | Reached | Task | Task with coverage |",
        "|---|---|---:|---|---|---|---|---|",
    ]
    add = lines.append
    sign = {-1: "Loss", 0: "Tie", 1: "Win"}
    for a, b in zip(decision["by_treatment"], record["chronological_pairs"], strict=True):
        add(
            f"| {a['phase']} | {a['challenge']} | {a['block']} | {a['reference']} → {a['candidate']} | {'Yes' if b['matched'] else 'No'} | {'Yes' if b['both_reached'] else 'No'} | {sign[a['task']]} | {sign[a['joint']]} |"
        )
    lines.extend(
        [
            "",
            "## Service histories",
            "",
            "Trial and job numbers start at zero. Coverage counts a qualified publication. Each empty run gives its first job and length. Refusals include startup and fallback. Vetoes count worker replies with at least one reason. A job without a solve has no numerical veto. The record preserves each reason and the first difference in each pair.",
            "",
            "| Trial | Phase and arm | Block | Challenge | Reached | Qualified | Empty runs | Vetoes | Peak refusals | Outcome |",
            "|---:|---|---:|---|---|---:|---|---:|---:|---|",
        ]
    )
    for r in trials:
        empty = ", ".join(f"{g['start']} × {g['length']}" for g in r["losses"]) or "—"
        outcome = "Both" if r["joint"] else "Task only" if r["task"] else r["measured"]["outcome"]
        add(
            f"| {r['trial']} | {r['phase']} / {r['mode']} | {r['block']} | {r['challenge']} | {'Yes' if r['reached'] else 'No'} | {r['qualified']}/{r['intervals']} | {empty} | {len(r['vetoes'])} | {r['peak_refusals']} | {outcome} |"
        )
    lines.extend(
        [
            "",
            "## Time and work",
            "",
            "Excess is the seal time minus the later of integration and the deadline. Percentiles use nearest ranks within a trial. Setup and drain fall inside the elapsed time. CPU includes the parent and waited children. Memory sums the parent peak and the child high-water statistic. Full attempt adds startup, checks after motion and recording. The phase receipts include preflight and gaps between starts.",
            "",
            "| Trial | Releases | p50 ms | p95 | p99 | p99.9 | Max | Setup s | Drain s | Elapsed s | CPU s | Peak MiB | Full attempt s |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for r in trials:
        d = r["tails"]["excess"]
        values = " | ".join(f"{d[k] / 1e6:.3f}" for k in ("p50", "p95", "p99", "p999", "max"))
        add(
            f"| {r['trial']} | {d['n']} | {values} | {r['resource']['setup_ns'] / 1e9:.3f} | {r['drain_ns'] / 1e9:.3f} | {r['elapsed_ns'] / 1e9:.3f} | {r['cpu_ns'] / 1e9:.3f} | {r['peak_rss'] / 2**20:.1f} | {r['host']['full_attempt_ns'] / 1e9:.3f} |"
        )
    lines.extend(
        [
            "",
            "## Communication",
            "",
            "One driver exchange includes a request and return. Worker jobs include the feedback handshake. Times below are pooled medians in milliseconds for describing the path. Every per-trial distribution, including p99.9 and maximum, appears under `tails`. The paths overlap. Adding medians would give a misleading cycle time.",
            "",
            "| Phase and arm | Driver exchanges | Round trip | Worker jobs | Outbound | Controller | Inbound | Validation | Feedback to ACK |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for name, r in record["arms"].items():
        t = r["tails"]
        values = " | ".join(
            f"{t[k]['p50'] / 1e6:.3f}"
            for k in ("worker_outbound", "controller", "worker_inbound", "validation", "feedback")
        )
        add(
            f"| {name} | {r['driver_exchanges']} | {t['driver_round_trip']['p50'] / 1e6:.3f} | {r['worker_exchanges']} | {values} |"
        )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    from .pins import ASSESSMENT

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    with args.out.open("x", encoding="utf-8") as f:
        f.write(render(checked(DATA / "assessment.json", ASSESSMENT)))
