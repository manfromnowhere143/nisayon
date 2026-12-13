# Can automation distinguish a rejected change from a bad request?

**13 December 2026 · installed software verification**

A case with `"contract": {"kind": []}` is malformed. On the earlier source,
`nisayon qualify` printed a traceback and returned 1. A caller could mistake
that status for a valid rejection. `nisayon-qualify qualify` returned 2 with a
JSON error. The same discrepancy occurred for object-valued `effects` and
`feedback`. It occurred before any owner execution.

[Six failing controls](before.txt) reproduce the problem at
`3688a11c614f21110cbc19c06ba9c2eb7ba74735`. They cover the primary and
confirmation cases. The workspace command now handles the same key and type
errors as the dedicated qualification command, scoped to the shared workflow.
The [22 workflow tests](workflow.xml) pass, including matching diagnostics,
empty standard output, no run directory and no condition reservations when
these cases are invalid. The [decision diagram](../../REVIEWER.md#read-the-decision)
shows how to interpret the result.

## What ran

The [installation check](../../../scripts/verify_installed_sdk.py) checks
the wheel's package files and entry point metadata against the installed
bytes. It invokes the generated SDK example and both actual console scripts
in a fresh directory. The SDK reopens each completed run and portable
archive. The commands also exercise refusal to overwrite, a missing seal,
review after moving owner source and an incorrect archive digest.

| macOS arm64 | Installed files compared | Commands checked | Qualification exits exercised | Receipt |
| --- | ---: | ---: | --- | --- |
| Python 3.12.13 | 159 | 14 | 0, 1, 2, 3 | [Run](python-3.12.13.json) |
| Python 3.13.14 | 159 | 14 | 0, 1, 2, 3 | [Run](python-3.13.14.json) |

Both environments passed `uv pip check` using one locally built source wheel.
[Source and artifact identities](verification.json) include the failed
baseline and the reviewed wheel. Package metadata still reads 0.2.0.
The immutable release is separate. No package tag or website changed.

## How the full checks finished

The [test record](test-matrix.json) identifies the tested code and the
digests used to compare test collections. On macOS 14.4 arm64 with
Python 3.12.13, `make check-base` completed in a fresh run with 2,964
passes and 102 skips. The skips include optional dependencies and an
unavailable original store. The separate `make check-native` profile
passed 225 checks with no skips. The profiles overlap.

Two earlier runs exhausted temporary space. The earlier revision had
76 failures or setup errors and the corrected code had 19. Each retry
matched the affected test names exactly and passed. The complete run
above used the same collection and skip set as the corrected attempt.
No case was removed to obtain a pass.

The reviewer proof preserved adoption, rejection, missing evidence and
review without the owner source. All 38 Mermaid blocks across 25 public
documents rendered to SVG with a positive view box. Only selected diagrams
received a visual review. The engineering inventory passes structural
checks and still lists open component and dependency reviews.

## What happens on the next change

The [additional controls](additional-checks.json) exercise a fresh confirmation
on the installed normalization example in a directory containing spaces and
a Unicode character. The initial expectation mistakenly used integer `0`
where the reference returned `0.0`. The exact comparator distinguished them
at `/action/1`. The first investigation passed and confirmation stayed
unresolved. We corrected the authored expectation and repeated the test
with new outputs.

Both interpreters then ran nine attempts for the first decision. On the
next decision they reused six investigation attempts and ran three fresh
confirmation attempts. Reusing the same confirmation condition failed with
exit 2. The portable review agreed after the owner project, previous stage,
condition store and new native run moved out of reach.

Both installations also verified all 80 inspection records without the
producer, reproduced the combined-case rejection and exercised bundle
summary, explanation, import and refusal of an incorrect digest. We checked
45 help paths and six usage errors per interpreter. A help check establishes
that the parser and help text load. It does not execute the described work.

## Reproduce

From a clean checkout with uv and Python 3.12 or 3.13 installed, choose an
unused temporary directory. These shell commands build the reviewed source
and exercise it outside the checkout. Repeat with `--python 3.13` and a
new directory for the second environment.

```sh
T=$(mktemp -d)
uv build --wheel --out-dir "$T/dist"
uv export --frozen --no-dev --no-emit-project --format requirements-txt --output-file "$T/runtime.txt" > /dev/null
uv venv --python 3.12 "$T/venv"
P="$T/venv/bin/python"
W="$T/dist/nisayon_workspace-0.2.0-py3-none-any.whl"
uv pip sync --python "$P" --require-hashes "$T/runtime.txt"
uv pip install --python "$P" --no-deps "$W"
uv pip check --python "$P"
"$P" -I scripts/verify_installed_sdk.py --wheel "$W" --out "$T/proof"
```

Keep `$T/proof` for the local records, including per-call stdout and stderr.
An unexpected result stops the check and leaves the attempt in place.
The [standard reviewer proof](../../REVIEWER.md) remains the shorter route
for source users. The [inspection study](../../experiments/results/sequential-audit-2026-12-13/README.md)
adds the separate finite-frame comparison.

## Decision and limits

The existing command contract assigns 2 to invocation errors. Python's
[argparse documentation](https://docs.python.org/3.12/library/argparse.html#exit-on-error)
uses that convention for argument errors. Python distinguishes
[wrong types from wrong values](https://docs.python.org/3.13/library/exceptions.html#TypeError).
[PEP 387](https://peps.python.org/pep-0387/) treats exceptions as part of
observable API behavior. We kept the SDK exception types and the recorded
checker identity intact. Neither changing the decision algorithm nor
rewriting previous evidence is needed.

The verification concerns one software workflow, two Python interpreters
and one platform. Invocation errors produced by argument parsing can still
use usage text. The wheel check requires no simulator or physical system.
It establishes neither universal compatibility nor a deployment decision.
