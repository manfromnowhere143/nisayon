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
