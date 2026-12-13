# Engine research and interface review

This packet retains the evidence for the
[13 December decision](../../engineering/ENGINE_REVIEW_2026-12-13.md). The review
maps 25 engineering areas plus SDK and CLI, using 41 versioned or dated source
entries. Inspection depth varies and is explicit in the
[ledger](../../engineering/engine-review-sources-2026-12-13.json). A mapped area
is not a qualified subsystem or completed component body review.

Runtime source and locked dependencies remain those of public base
`844e0804b616525aa8043a14484f8edbb17ed5cc`. The only new executable is a bounded
research audit. No robot, GPU workload, external API experiment or physical
pilot ran. Paper results remain author-reported except for the limited local
execution identified below.

| Evidence | Observed result | Scope |
| --- | --- | --- |
| [Exact arithmetic audit](boundary-audit.json) | Three stopping horizons, 24 recurrence/traversal comparisons, session-aliasing and absolute-requirement controls pass | Exposed development controls, no selector benchmark |
| [Focused tests](targeted.xml) and [log](targeted.log) | 318 pass, zero skips, 67.49 seconds | Current SDK, CLI, numeric, measurement and finite-engine paths |
| [Source reviewer proof](reviewer-proof.log) | Adoption, rejection, incomplete-evidence refusal and portable review pass | Exposed pure-Python software case |
| [Installed wheel](wheel-review.json) | Same proof passes outside Git; both command entry points load | Python 3.12.13, macOS 14.4 arm64; no new package release |
| [DRIVE smoke tests](drive-smoke.log) and [source receipt](drive-smoke.json) | Six pass in 0.025 seconds | Pinned upstream helpers; live-study results not reproduced |

The wheel harness's [initial attempt](wheel-initial-attempt.json) expected the
wrong exit status for a nonexistent run. A nonexistent plan is invocation error
`2`; removing a seal from a valid run is unresolved `3`. The expectation was
corrected and the attempt retained. Production code did not change.

## Reproduction

From this source checkout:

```sh
uv sync --frozen
uv run --frozen python experiments/frontier_review01/audit.py \
  --out .nisayon/frontier-review-reproduction.json
cmp .nisayon/frontier-review-reproduction.json \
  docs/reviews/engine-review-2026-12-13/boundary-audit.json
make reviewer-proof
uv run --frozen pytest \
  tests/qualification/test_workflow.py \
  tests/qualification/test_execution_controls.py \
  tests/qualification/test_review_bundle.py \
  tests/qualification/test_numeric_transport.py \
  tests/qualification/test_applicability.py \
  tests/qualification/test_check_measurements.py \
  tests/engine/test_identifiability.py tests/test_predictive_sufficiency.py \
  tests/instrumentation -ra
```

Build the wheel with `uv build --wheel`. Export runtime requirements from the
frozen lock with `uv export --frozen --no-dev --no-emit-project --format
requirements-txt --output-file <requirements-file>`. In a new directory outside
Git, create a Python 3.12 environment, run `uv pip sync --require-hashes` on that
file, then install the wheel with `uv pip install --no-deps`. Run both
`nisayon-qualify --help` and `nisayon qualify --help`. Copy
`scripts/reviewer_proof.py` there and run it with the installed Python's `-I`
flag and a new `--out` directory. The retained receipt gives the exact calls,
artifact hashes and initial failed expectation.

For DRIVE, obtain only the pinned source files named in
[drive-smoke.json](drive-smoke.json), preserving `src/` and `tests/`. Use a
separate Python 3.12 environment with the recorded NumPy/SciPy versions and run
`python -m unittest discover -s tests -v` from that root. Do not run the
log-dependent experiment tests and interpret absent data as a failed algorithm.
The upstream README states that the live-study archives are excluded. No
third-party source is vendored in this packet.

The [source inspection record](source-inspection.json) binds selected files.
The [verification receipt](verification.json) records documentation, formatting,
inventory and diagram checks. The previous 2,920-pass full suite belongs to the
earlier compound integration and is not claimed as a fresh run here. Human
engineering time, complete owner cost and provider charges were not measured.
