# Combined-change source integration

13 December 2026. This review reconciles the completed offline compound study,
the finite joint-evidence addendum and the current-source documentation.
The public base is `8152cbe9a0302cc2e8b7519e287a4e56cd3c34d9`; the original
protocol commits `a98cf037` and `efa89ed6` are preserved in the source ancestry.
The finite addendum was frozen separately at `66e759fc` before execution.

The recovered producer, handlers, verifier and all pinned study artifacts retain
their original bytes. The original packet digest remains
`324d69c9b11aa6d5be7ec5e764ec861d9218274d5faf691b23b4efbebba4ebfc`.
Its authored reserved-development subset was already exposed; recovery and
reproduction do not turn it into independent validation.

Fresh relocated review passed. The [commands](commands.json) retain its output
and 187 passing targeted tests, zero skips. The
[finite addendum](../../experiments/results/compound-decision-proof-2026-12-13/README.md)
retains eight cases, 156 constraint-order checks and 58 passing tests, zero skips.
Full source checks and diagram rendering are recorded separately in this directory.
The [full source check](source-checks.json) passes: **2,920 tests passed, 102
skipped** in 672.18 seconds of pytest execution. Ruff checking and formatting
pass; documentation checking reports 424 files, 35 Mermaid blocks and zero link
or fence errors. These are base-profile skips; the optional native profile was
not rerun. Hosted CI and Linux were not exercised.

The reviewer proof passes with software adoption, rejection, missing-seal
unresolved and portable adoption; deployment stays unresolved. Its own clock is
5.244 seconds after setup. The [fresh reproduction](fresh-reproduction.json)
executes all 72 study records and verifies them again; the finite result matches
the retained bytes exactly. These repetitions check the executable commands,
not independent scientific replication.

All [four changed diagrams](diagram-checks.json) render successfully. The first
renderer attempt could not locate its cached Chrome; the successful run uses
the installed browser in a temporary headless profile. The new README diagram
was visually inspected and changed to a readable vertical layout. Both the
initial failure and the superseded rendering are retained.

Every observed duration is a local software measurement, not a complete-cost claim.

The README, implementation map, state map, review route, progress journal and
experiment index now distinguish fixed-reference reuse from combined-state
acceptance. Source registration adds the actual example and reader files without
promoting pending body reviews. The 3 December literature cutoff is unchanged;
the dated source assessment includes the corrected and closer prior work.

Environment: macOS 14.4 arm64, Python 3.12.13, existing frozen dependency lock.
Linux, physical hardware, an independent pilot, hosted CI and website deployment
are outside these checks. The public package version is unchanged. Scientific
qualification and complete owner-cost benefit remain unresolved.
