"""A lossless index of baseline public prose blocks and scoped verification records."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import subprocess
import tarfile
from pathlib import Path

BASE = "2e5dea2d4f4322b26961f3882e2b6d99b58db068"
ROOT = Path("docs/reviews/verification-2026-12-15")
TARGET = ROOT / "requirements.json"


def sections():
    # Read the immutable public tree. Never substitute a private worktree's extra material.
    names = (
        subprocess.check_output(
            ["git", "ls-tree", "-r", "--name-only", BASE, "--", "README.md", "docs"]
        )
        .decode()
        .splitlines()
    )
    names = [name for name in names if name.endswith(".md")]
    archive = subprocess.check_output(["git", "archive", BASE, "--", *names])
    with tarfile.open(fileobj=io.BytesIO(archive)) as tree:
        for name in names:
            raw = tree.extractfile(name).read()
            lines = raw.decode().splitlines()
            # Include headings, table rows, code and quotations as well as narrative.
            # Text may contain multiple claims. Every sentence inherits the block's status.
            spans = []
            start = 0
            for i, line in enumerate([*lines, ""], 1):
                if not line.strip():
                    if start:
                        spans.append([start, i - 1])
                        start = 0
                elif not start:
                    start = i
                elif re.match(r"^(?:[-*] |[0-9]+[.)] |#|\|)", line):
                    spans.append([start, i - 1])
                    start = i
            yield name, raw, lines, spans


def build():
    claims = {}
    for name, raw, lines, spans in sections():
        claims[name] = dict(sha256=hashlib.sha256(raw).hexdigest(), lines=len(lines), blocks=spans)
    rows = []

    def add(key, requirement, method, owner, threshold, evidence, status):
        rows.append(
            dict(
                id=key,
                requirement=requirement,
                method=method,
                owner=owner,
                margin=threshold,
                evidence=evidence,
                status=status,
            )
        )

    engineer = "Nisayon verification maintainer"
    owner = "Daniel Wahnich, simulation design"
    add(
        "B0",
        "Clean installed suite at public baseline",
        "Test",
        engineer,
        "zero failures",
        "anomalies.json",
        "failed",
    )
    add(
        "B1",
        "Stored 31/32 sender confirmation satisfies the original requirement",
        "Inspection",
        engineer,
        "32/32",
        "docs/experiments/results/lift-sender-2026-12-14/README.md",
        "failed",
    )
    add(
        "B2",
        "Replaying a portable Lift record without the original execution store licenses deployment",
        "Test",
        engineer,
        "valid full adjudication",
        "docs/reviews/coverage-2026-12-15/README.md",
        "unsupported",
    )
    add(
        "B3",
        "Native capture and score dependencies are routed as declared in this study",
        "Test",
        engineer,
        "all three route vectors and mandatory refresh",
        "sdk.json",
        "supported_for_routing_only",
    )
    add(
        "D0",
        "Every assignment is paired and metadata-only changes preserve the null trace",
        "Test",
        engineer,
        "2176 complete records and 128 matched nulls",
        "frame.json",
        "supported_on_development",
    )
    add(
        "G1",
        "One-change conditional false acceptance and false rejection",
        "Analysis",
        owner,
        "each modeled null upper at most 0.055",
        "operating.json",
        "supported_in_model_only",
    )
    add(
        "G2",
        "No excess false reuse on measured adverse cases",
        "Demonstration",
        owner,
        "missed at most 5%, abstention separate",
        "costs.json",
        "finite_only_where_defined",
    )
    add(
        "G3",
        "Agreement matches exhaustive testing including abstentions",
        "Test",
        owner,
        "no loss",
        "frame.json",
        "failed",
    )
    add(
        "G4",
        "Halve complete cost per correct decision at matched error",
        "Analysis",
        owner,
        "at most 0.50 of best eligible A1 or A2",
        "costs.json",
        "unresolved",
    )
    add(
        "G5",
        "Improve on an eligible sequential comparator",
        "Test",
        owner,
        "strict gain at matched quality",
        "relative.json",
        "unverified",
    )
    add(
        "P0",
        "Physical measurement, consequence and owner value transfer",
        "Demonstration",
        None,
        "owner-defined requirements absent",
        "docs/OWNER_COMPARISON.md",
        "unverified",
    )
    return dict(
        schema="nisayon.fixed_weight.requirements.v1",
        public_baseline=BASE,
        scope="Root README.md and every Markdown document under docs at the baseline. Machine results, logs, archived source files and later additions are outside this prose index.",
        interpretation="Each [first,last] is an inclusive 1-based line range. Every assertion in each block inherits the default below. No linked document automatically promotes a claim. The scoped study records are distinct and never change historical adjudications.",
        default=dict(
            status="unverified",
            owner=None,
            method="Inspection",
            evidence=None,
            reason="No assignment of individual ownership and confirmation in this study. Keep the original source and any earlier narrower evidence.",
        ),
        files=len(claims),
        blocks=sum(len(x["blocks"]) for x in claims.values()),
        claims=claims,
        study=rows,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--expand", action="store_true")
    args = parser.parse_args()
    result = build()
    data = (json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n").encode()
    if args.write:
        with TARGET.open("xb") as f:
            f.write(data)
    elif TARGET.read_bytes() != data:
        raise ValueError("public requirements inventory changed")
    if args.expand:
        for name, _, lines, spans in sections():
            for a, b in spans:
                print(
                    json.dumps(
                        dict(
                            path=name,
                            first=a,
                            last=b,
                            text="\n".join(lines[a - 1 : b]),
                            **result["default"],
                        )
                    )
                )
    else:
        print(result["files"], "documents,", result["blocks"], "public text blocks")


if __name__ == "__main__":
    main()
