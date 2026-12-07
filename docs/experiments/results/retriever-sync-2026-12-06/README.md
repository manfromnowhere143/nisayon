# Preserve the first synchronized record

6 December 2026. Retriever's multiprocessing scheduler drops matching records
at zero and negative logical timestamps, while its Dora scheduler accepts them.
Linfeng reported this in [issue #11](https://github.com/openretriever/retriever/issues/11).
This investigation reproduces the effect in an actual worker and submits the
[correction as PR #29](https://github.com/openretriever/retriever/pull/29), against
release commit `3c77e23bee0b329a74cb5fd86770b6ba46813402`.
The [delivery receipt](delivery.json) verifies the destination, author, exact
body and candidate `95f6fdedf07d661ed19a1aa8c5a162355d611664`.
On 7 December, Linfeng merged the correction as
`b6764a595982a6fde9e7e57a4970a93be6270fcf`. The
[merge receipt](../../../contributions/retriever-29-merge-2026-12-07.json)
verifies all seven accepted file identities and records successful merged-commit
CI, including its docs build, separately from the cancelled docs-only workflow.
The results below remain the original 6 December executions; none was rerun for
this acceptance update.
The [hosted checks](upstream-checks.json) pass on that head: release gates,
Rerun 0.38 compatibility and the documentation workflow. Those results are
separate from the local test counts and human review.

The scheduler used `0.0` to mean that no timestamp had executed, then required
every candidate to exceed it. The correction keeps that state as `None` until
the first matching record. Later records must still exceed the last execution.
Both backends also exclude non-finite synchronization candidates before sorting
or advancing execution state. This extends the existing event-time contract
with an explicit finite domain; it introduces no new clock estimator or
scheduler framework.

```mermaid
flowchart TB
    A["Matching input timestamps"] --> B["Exclude non-finite candidates<br/>sort remaining timestamps"]
    B --> C{"No previous execution<br/>or later timestamp?"}
    C -->|yes| D["Record timestamp<br/>sample and execute"]
    C -->|no| E["Suppress duplicate or late record"]
    D --> F["Verify output timestamp and value<br/>actual multiprocessing worker"]
```

## Observations

| Check | Original source | Correction |
| --- | --- | --- |
| 17 new regressions plus 12 existing clock/reset checks | 22 pass, 7 fail | 29 pass |
| Actual worker, three changed-condition traces | 9 of 14 expected records received | 14 of 14 received, exact timestamps and values |
| Dora dispatch with native sampling and publication, same traces | 14 of 14 | 14 of 14 |
| Full suite on the supported local dependencies | Not used as a baseline aggregate | 642 pass, 2 skip after review correction |

The seven original-source failures include two real worker executions. A
three-record sequence beginning at zero loses its first record; one beginning
at `-2.5` retains only its positive final record. The tests also cover positive
starts, reordered buffers, duplicate timestamps, late records and initially
unmatched inputs. The original-source comparison retains the old test's
documented asymmetry; the correction updates that expectation explicitly.

After the implementation freeze, confirmation changes timestamps, values and
sequence lengths. The expected output is `(timestamp, 1000 * left + right)`.
Agreement between backends alone is insufficient: each complete output sequence
is checked against those assigned inputs. The original source loses five
nonpositive records; the positive translation passes. These constructed cases
come from the same investigator and are not independent evaluation or estimates
of field failure rates.

## Review exposed a missing boundary

An [automated review](https://github.com/openretriever/retriever/pull/29#discussion_r4817867932)
identified a case outside the initial finite-only controls: a first NaN becomes
the last execution timestamp and blocks later finite comparisons. Native
dispatch reproduces this in both schedulers; positive infinity has the same
effect. The first submission was therefore amended before publication here.

The [review follow-through](review-results.json) adds 15 cases for NaN and both
infinities, one or two fields, later valid records and actual worker outputs.
The initial submission fails 13: twelve dispatch cases and the negative-infinity
worker case. Two batched worker controls pass on that source; they are not
presented as NaN-starvation reproductions. The final suite passes all 15, and a
rerun of the earlier confirmation inputs preserves all 14 records on each path.
That rerun uses exposed inputs, not fresh confirmation.

The correction filters synchronization candidates in both backends. It does not
change shared-buffer ingestion or the semantics of other clocks. The
[initial source](initial-source.json), [initial patch](initial-candidate.patch),
[review freeze](review-candidate-freeze.json) and
[verified reply](review-reply.json) preserve this change in scope.

## Evidence and reproduction

[Results and command receipts](results.json), [protocol](protocol.json),
[decision register](decisions.json), [initial freeze](candidate-freeze.json),
[final source identities](final-source.json), [confirmation inputs](confirmation-inputs.json)
and the [upstream patch](candidate-with-tests.patch) retain the comparison.
The input file keeps its original private freeze locator so its bytes remain
unchanged; the same freeze is published here. Retriever source in the patch
remains under its [Apache-2.0 license](UPSTREAM-LICENSE).

In a checkout of the base revision with compatible test dependencies installed,
apply the patch and run:

```sh
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest tests -q -rs
npm --prefix docs-site run build
```

For the separate confirmation, set `RETRIEVER_ROOT` to that checkout and
`PACKET` to this packet's absolute directory:

```sh
PYTHONPATH="$RETRIEVER_ROOT/src:$RETRIEVER_ROOT/tests/core" \
python "$PACKET/confirm_native.py" "$RETRIEVER_ROOT" \
  "$PACKET/confirmation-inputs.json" candidate-confirmation.json
```

The driver writes semantic `matches` fields; an exit code of zero only records
execution. For the original-source control, restore only
`src/retriever/rt/backend/multiprocessing/scheduler.py` from the base revision
in an owned disposable checkout and run the same confirmation. The test module
must remain available. [Both](candidate-confirmation.json)
[outcomes](original-confirmation.json) are retained.

Local verification used Python 3.12.13, pytest 9.2.0, Rerun 0.45.0 and Node
22.18.0 on macOS arm64. The first recording check loaded unsupported Rerun
0.23.4 and failed one case; the supported version passes all 41 recording checks.
An initial full-suite attempt exposed the same old dependency in a subprocess
that replaces `PYTHONPATH`. A separate validation environment resolved it without
changing the earlier experiment environment. Both failed attempts remain in the
receipts. The final suite's skips are the absent optional FastAPI module and an
existing test requiring a full pipeline setup.

The docs build passes with a missing-404-entry warning. Its setup required Node
22 and a local npm install because `npm ci` rejected missing optional lock
entries; no lockfile change is included. Changed tests pass Ruff, and the new
test passes Black. The three affected library files have 82 lint diagnostics
versus 83 at the base revision; finite filtering also removes one redundant
`list()` call. No diagnostic is introduced. The existing test has a pre-existing
Black formatting failure.

## Scope and follow-through

Dora was exercised through public scheduler dispatch and native I/O, not its
distributed runtime. Exact timestamp equality remains required; `tolerance`
is still unused. In-process stepping, resets, clock jumps, arbitrary malformed
buffer ordering, other clock types, float precision limits, physical clock
calibration and hard deadlines are not qualified. The finite candidate guard
does not establish general transport validation. Five-second test timeouts are
failure bounds, not real-time promises.
Command timings omit research, setup, review and owner effort.

The [thread reconciliation](thread-readback.json) also confirms that our
recording fixes #3 and #23 are merged. Linfeng completed his related replay and
optional-value fixes in #25 and #26. Their current-release composition passes
the 41 recording checks. No additional reply was requested on #23. The new
contribution addresses his separate scheduler issue; discovery remains credited
to him. Physical measurement, camera-change qualification, Ricci controller
gates and independently measured owner value remain open.
