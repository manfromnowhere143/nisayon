# What can the next engineer approve?

**15 December 2026 · 0.3.0rc6 source candidate.** One passing investigation
can hide a failed confirmation. Four deliberately damaged change records
also produced software adoption on 0.3.0rc5. Both corrected interfaces now
refuse those records. No evidence yet shows that a new engineer reaches a
better decision with either interface.

The [one external intake](EXTERNAL.md) changed the inventory reader's account
of missing evidence. It could not settle the proposed UR5 placement change.
The source supplies no corrected position panel. Keep that decision open.

[Run the clamp](../../QUICKSTART.md#run-a-change-that-fails-confirmation) ·
[Reproduce the controls](../../../examples/qualification/decision_review/README.md) ·
[Inspect the installation](installation.json) · [Read the pre-test design](DESIGN.md)

## Read one decision

Use a trusted copy of the receipt digest held separately from the arriving
directory. Keep the referenced protocol, reservation snapshot, stage archives
and any referenced prior bundle. The reviewer needs no producing project.

```sh
nisayon review receipt.json --change --sha256 "$PIN"
```

```python
from nisayon.review import ChangeReport, review_change


def receive(pin: str) -> ChangeReport:
    return review_change("receipt.json", expected_sha256=pin)
```

The receipt is captured once. Its digest is checked before following links.
Recompute the plan identities, obligations, reuse and decisions from the
linked records. A mismatch with the recorded decision leaves the change
unresolved. A malformed link can instead prevent inspection.

| Whole-change exit | Meaning |
| --- | --- |
| 0 | The declared software relation passes. |
| 1 | The change was checked and rejected. |
| 2 | The supplied evidence or input was refused. The SDK raises `ReviewError`. |
| 3 | A decision remains unresolved. |

Deployment remains unresolved throughout. Single-packet study readers have
a different question. On both installed versions of Python, the retained
[Lift quota study](../../experiments/results/lift-sender-2026-12-14/README.md)
exited zero, reported 31 of 32 required lifts and returned no software
decision. No new reset was assigned.

## Comparative evidence

| Same 14 authored records | Correct | False software approvals | Missed required refusals | Valid adoptions kept |
| --- | ---: | ---: | ---: | ---: |
| [0.3.0rc5 digest and direct inspection](historical.json) | 10 | 4 | 4 | 1/1 |
| [0.3.0rc6 digest and direct inspection](paired.json) | 14 | 0 | 0 | 1/1 |
| [0.3.0rc6 pinned receipt command's SDK](paired.json) | 14 | 0 | 0 | 1/1 |

The same four records account for both historical error columns. Two
replaced a required protocol or reservation digest with null. One replaced
an investigation reservation with null. Another changed a confirmation
reservation schema. I recomputed the outer digest, so refusing a stale outer
pin alone could never catch them. These were authored controls after defect
discovery, drawn from three executions. They do not estimate an incidence
rate. The suite also includes a true early rejection, a later rejection, two
unresolved records, a missing file, a spent condition, an unsupported version,
a wrong digest and a stage presented as a whole change.

The corrected paths share the semantic reader. The direct path hashes
the receipt before calling `inspect_change` on a stable directory. The
single call binds the digest to the exact captured receipt. Neither path
establishes honest authorship, immutable storage or independent truth.
[in-toto](https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md)
and [SLSA](https://slsa.dev/spec/v1.2/verifying-artifacts) distinguish
subject identity and verification against expectations. No new signature
or trust service was introduced.

Four interleaved repetitions of the complete suite gave median times of
177.10 ms direct and 175.44 ms with the receipt on this run. A previous
build gave about 209 ms for both under a different local load. These
in-process times include hashing, successful reads and failures. They
exclude startup, transfer, authoring, onboarding, engineering effort and
maintenance. There is no supported speed or economic advantage.

## What survived the update

The audit base is `7902b76d`. At [runtime source `0bef6033`](https://github.com/manfromnowhere143/nisayon/commit/0bef603352998026bc08e32eef11683551526259)
the 40 qualification and review files passed mypy 2.4.1 under the native
profile, down from seven errors. The decoder now checks for a JSON object,
the strict numeric guard narrows the accepted types and the archive prefix
map has an explicit type. These runtime checks avoid unverified casts and
parallel stubs. See [mypy narrowing](https://mypy.readthedocs.io/en/stable/type_narrowing.html)
and the [typing distribution specification](https://typing.python.org/en/latest/spec/distributing.html).

Changing shared files alone caused six historical slider refusals. I retained
one [directional mapping](../../../src/nisayon/engine/_slider_history.py)
between two complete source quartets. Reproduction checks the evaluator,
decoder, declaration and archive files as a unit. Only the binding check
changed in the slider evaluator. [Regression tests](../../../tests/engine/test_slider_revisions.py)
match all six whole result digests, reject mixed sources and local drift,
and prevent continuing an old campaign under a changed producer. A future
revision needs a fresh review. This does not authenticate an installation.

Both isolated base installs matched all 192 runtime files to source and wheel.
On Python 3.12.13 and 3.13.14, valid strict consumers passed, six intentional
type errors were detected, and the [83-response replay](../sdk-discovery-2026-12-14/replay.py)
preserved 22 reviews, 16 assessment mismatches, 12 checker incompatibilities
and 33 source requirements. The command returned the expected codes on
14 cases from each producer version on each interpreter, 56 checks in total.
The older replay removes its declared inspecting-tool metadata from native
software comparisons. Slider results are compared in full.

An independent clean-copy rehearsal first failed under a macOS temporary
directory with a symlinked parent. The old producer checked a resolved
protocol against an unresolved root. After checking the destination itself,
the producer now resolves its output root before planning. A separate rc5
reproduction with an existing `parent/..` also exited 2 before reservation.
The normalized path exited 1 on the clamp. Both spellings now reach that
same rejection. Existing destinations and dangling destination symlinks
still exit 2 without reserving inputs. The original symlink fix preceded
the separately requested `..` reproduction. No further runtime edit was
needed. This is a usability correction.

```sh
uv sync --frozen --group native
uvx --from mypy==2.4.1 mypy --no-incremental --follow-untyped-imports --python-executable .venv/bin/python src/nisayon/qualification src/nisayon/review
uv run --frozen pytest tests/evaluation/test_evaluation_external.py tests/qualification/test_change.py tests/qualification/test_change_receipt.py tests/engine/test_slider_revisions.py tests/qualification/test_decision_trial.py tests/qualification/test_camera_decisions.py
uv build --wheel
```

See the [check record](checks.json) for the exact scope and skipped tests.
Only source was updated. The hosted prerelease and manual CI remain separate.

## What remains to be measured

The [owner comparison](../../OWNER_COMPARISON.md) governs the product claim.
The [native first-use pilot](NATIVE.md) and [interface pilot](DESIGN.md)
are smaller separate tests. Assignment is by engineer within matched pairs.
Score unassisted first decisions before time savings. Even one false approval
in the new arm vetoes a positive pilot result. Blank forms give an incomplete
study, never a zero-error finding. The [custodian procedure](../../../examples/qualification/decision_review/README.md)
covers missing responses, timing, log custody and the separate camera exercise.

[Developer randomization](https://arxiv.org/abs/2507.09089v2),
[the later selection analysis](https://metr.org/blog/2026-02-24-uplift-update/)
and [research on overreliance](https://arxiv.org/abs/2102.09692v1) motivate
recording eligibility, declines, assistance and false approvals.
[Wu and Ding](https://arxiv.org/abs/1809.07419v5) distinguish the sharp null
used here from an average-effect claim. The [matched binary method](https://arxiv.org/abs/2609.03227)
does not directly give an interval for a count of eight per engineer.

For camera work, compare [held-out fit selection](https://arxiv.org/abs/2609.10082)
against requiring a unique inverse in the task region first, plus two
fixed fits. [Ray and reconstruction errors](https://arxiv.org/abs/2608.05066)
motivate an external displacement reference. Synthetic checks cover wins,
losses, invalid readings and reversals when the reference is ambiguous.
There has been no new physical acquisition or measured calibration benefit.
