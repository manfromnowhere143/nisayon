# SDK and CLI contract review

**Follow-up on 13 December.** [Installed-wheel verification](../reviews/sdk-cli-publication-2026-12-13/README.md)
found an exception to the exit contract below. Three malformed fields produced
a traceback and exit 1 on the workspace command. The correction and six
regressions preserve exit 2 for these inputs. Both packaged commands and
the SDK example ran on macOS arm64 with Python 3.12.13 and 3.13.14. The
earlier measurements below remain specific to their source revision.

**13 December 2026 · current-source software review.**

Retain the existing Python SDK and thin command-line entry points. Their useful
property is a reproducible, scoped decision with explicit incomplete evidence.
This review exercises that contract; it does not establish universal correctness
or justify a new framework.

The [25 October SDK review](../SDK_REVIEW_2026-10-25.md) already corrected plan
compatibility and byte-binding issues and checked installation outside Git. The
new review checks the current public source at base
`844e0804b616525aa8043a14484f8edbb17ed5cc`, with no production source or lockfile
change. The package metadata still reads `0.2.0`; use the source revision and
artifact hash to identify this build. This is not a new package release.

| Contract | Current finding | Remaining limit |
| --- | --- | --- |
| Public Python behavior | `nisayon.qualification` exports the existing workflow; CLI commands call the same implementation. Existing tests cover plan and result behavior. | A compatibility claim includes arguments, return values, exceptions and semantics. Do not silently change these while adding a provider. |
| Structured input | Shared JSON decoding refuses duplicate keys, nonfinite values, nonzero underflow and excessive nesting. Evidence binds the exact consumed bytes. | The internal sorted JSON representation is not a claim of RFC 8785 conformance or physical truth. |
| Process contract | Qualification results use JSON; scoped decisions have explicit exit meanings. Invocation errors are distinct from a valid run that cannot decide. | Argument-parser failures use ordinary argparse diagnostics; not every stderr message is JSON. |
| Interruption and recovery | Existing controls preserve unfinished receipt prefixes and terminate controlled descendants. New outputs refuse overwrite. | A valid prefix is incomplete evidence; it must not be promoted to success or silently resumed under changed inputs. |
| Packaging | Fresh wheel, locked runtime dependencies, both command entry points and reviewer proof exercised outside Git. | macOS/Python 3.12 only in this review; optional hardware, GPU and simulator profiles were not exercised. |
| Portable inspection | The reviewer proof verifies an exported artifact after the owner source becomes unavailable. | Integrity and input identity do not authenticate physical observations or grant deployment authority. |

The conventions were assessed against
[PEP 387](https://peps.python.org/pep-0387/),
[PyPA entry points](https://packaging.python.org/en/latest/specifications/entry-points/),
the [Command Line Interface Guidelines](https://clig.dev/) and
[SLSA provenance v1.2](https://slsa.dev/spec/v1.2/provenance).
PEP 387 is Python's own policy, used here as a compatibility reference; Nisayon
does not claim certification under these documents. Build provenance and
scientific validity remain different obligations.

## Verification and an exposed harness error

The focused suite passed **318 tests in 67.49 seconds**, with no skips. It covers
qualification workflow, execution controls, review bundles, numeric transport,
applicability, measurement reassessment, finite identifiability and prediction,
and instrumentation. The [packet](../reviews/engine-review-2026-12-13/README.md)
retains the exact command and JUnit result. The previously published full-suite
result remains historical; it is not relabelled as a new full-suite run.

The installed-wheel harness initially expected exit `3` for `inspect` on a
nonexistent run directory. The command correctly returned invocation error `2`
with a JSON error because no plan existed. The harness was corrected. The
existing reviewer proof separately removes the seal from a valid run and checks
the unresolved exit `3`. Both the failed expectation and successful continuation
are retained, without a runtime change.

Exit status must always be interpreted with the command and output schema.
For decision-producing qualification commands, `0`, `1`, `2`, `3` distinguish
supported software behavior, rejection, invocation failure and unresolved
evidence. A successful transport or bundle-verification command does not itself
mean the contained candidate is accepted. The
[native qualification guide](../NATIVE_QUALIFICATION.md) and
[reviewer guide](../REVIEWER.md) remain the executable user path.

## Requirements for a statistical extension

Implement one optional evidence producer behind the existing check boundary
before proposing new public API. Its record must identify the estimand, units,
sample/population identities, policy and scorer revisions, session blocks,
missing observations, allocation and stopping rules, error budget and bound
interpretation. An optimized stopping predicate is not automatically a reportable
upper confidence bound. Binary and graded data must use their declared paths.

The provider must reproduce uninterrupted and interrupted readback, retain every
attempt, refuse stale evidence and leave existing confirmation obligations in
force. Exact null controls, ties, dependence counterexamples and numeric boundary
cases precede owner-facing use. A changed scorer may preserve raw observations
while invalidating a prior score. A changed population or physical state requires
an applicability argument even when files are unchanged.

Only a justified improvement warrants a public contract change. Preserve the
current fixed procedure as a fallback and compare complete user work before
adding commands, services, dependencies or a general planning interface.
