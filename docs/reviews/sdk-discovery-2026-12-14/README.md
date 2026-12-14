# Can the recipient recover the decision?

I gave one entry point the retained software and simulation packets.
The first implementation could identify the slider campaigns but
failed to review all six. Two files in the original evaluator were
bound by digest. I kept both files byte for byte and moved the routing
logic outside them. The original checkpoints now work.

The [installation record](installation.json) includes the build identity,
the two Python environments, the observed decisions and the failures.
I built the wheel from [8dfd6a86](https://github.com/manfromnowhere143/nisayon/tree/8dfd6a865a850f98c6113776361610a8a8125804)
with uv 0.11.28. Its SHA-256 is
`9c58404c5eaa321e312a9c6a99e20d3fb0d642037d94a52ff1485982f1ac9077`.

## Try the developer preview

Use the source tree for 0.3.0rc5 and Python 3.12 or 3.13. The v0.2.0
GitHub prerelease predates these commands. The base installation needs
neither a simulator nor access to the project that produced a packet.

```sh
ROOT=$PWD
T=$(mktemp -d)
uv build --wheel --out-dir "$T/dist"
uv export --no-header --frozen --no-dev --no-emit-project --format requirements-txt --output-file "$T/runtime.txt" >/dev/null
uv venv --python 3.12 "$T/env"
uv pip sync --python "$T/env/bin/python" --require-hashes "$T/runtime.txt"
uv pip install --python "$T/env/bin/python" --no-deps "$T"/dist/*.whl
uv pip check --python "$T/env/bin/python"
cd "$T"
export PATH="$T/env/bin:$PATH"
nisayon --version
nisayon doctor --installed
nisayon discover lift
D="$ROOT/docs/experiments/results/lift-sender-2026-12-14"
nisayon review "$D/quota.nisayon.zip" --identify
nisayon review "$D/quota.nisayon.zip" --sha256 5bf6c1d78babac96ebbe6fa35fd96d719a97c9cffc172d2e419c47c9071e964e
```

The last command uses the earlier A and B files alongside the quota
packet. In `result.original.robust` the proposed rule missed one lift.
It saved 67 commands. I rejected it because all lifts were required.
The [frozen assignment](../../experiments/results/lift-sender-2026-12-14/README.md)
also explains why a fixed trigger beat the learned rule under the
same cap. No simulator runs during this check.

## Use the SDK

In the same shell, inspect a development record with conflicting task
outcomes. The external pin in this example comes from the published
record. For an owner case, retain the trusted digest separately.

```sh
python -I - "$ROOT" <<'PY'
from pathlib import Path
import sys
from nisayon.review import discover, identify, review

path = Path(sys.argv[1]) / "docs/experiments/results/g1-observation-2026-12-14/pair.nisayon.zip"
print(identify(path)["reader"])
checked = review(path, expected_sha256="b316d9d7cc8abfadd08dd07e9c2a71815a7685abd18ed86f25e00095afb7a263")
print(checked["status"], checked["result"]["outcome"])
print(discover("drive clock"))
PY
```

Expect `drive` and `reviewed unresolved`. The two histories remain
compatible with the observation. Review can reproduce an unresolved
conclusion. The channel and timing are modeled.

## Read a result

| Operation | What it checks | What the recipient needs |
| --- | --- | --- |
| `nisayon review FILE --identify` | Canonical archive, supported format, membership, member hashes and required reader | A bounded regular file. Identification supplies no verdict or proof of origin. |
| `nisayon review FILE --sha256 SHA256` | The captured packet against an external pin, followed by the specific reader | The trusted digest, any named adjacent archives and the matching implementation for check execution records |
| Add `--checkpoint CHECKPOINT` | Slider or G1 contact campaign history | The independently retained campaign tip |
| Add `--reading R --error E` | Direct Lift trials compatible with a scalar and absolute error | Exactly the observation format, decimal or fractional inputs and nonnegative error. With neither argument the reader checks the bounded conflict. |
| `nisayon-qualify review-change DIRECTORY` | The composed investigation and confirmation | The change directory. A single member packet establishes only its own stage. |

The SDK returns a versioned identity or report. It raises
`nisayon.review.ReviewError` with a `kind` for review refusals.
The CLI writes reports as JSON on stdout. For review errors it writes
a diagnostic on stderr and exits 2. Syntax errors use argparse.
Software decisions use 0 for adopt, 1 for reject and 3 for unresolved.
A saved assessment mismatch also returns 3 and identifies the differing
fields. For other readers, 0 means a completed review. Inspect
`result` for the domain outcome. Deployment remains unresolved.

Only fixed readers are dispatched. A file name, code inside a packet
or a claimed producer cannot select a plugin. A hint from two bounded
local headers chooses a candidate schema. The existing transport
checks the entire captured archive before dispatch. Related files
have fixed local names and their own chain of expected identities.
A digest cannot validate the producer's measurements or establish
that all attempts were enrolled.

## Reproduce the compatibility check

```sh
python -I "$ROOT/docs/reviews/sdk-discovery-2026-12-14/replay.py" "$ROOT"
```

The [inputs](inputs.json) freeze every tracked `.nisayon.zip` at
[the prior revision](https://github.com/manfromnowhere143/nisayon/tree/54036627079d6c429a36c77fc464086c84d40b7d).
The [responses](responses.json) retain every outcome including
refusals. The unit here is an archive, including related examples
and test fixtures. These are compatibility checks, not independent
robot trials.

| Result | Archives | Consequence |
| --- | ---: | --- |
| Reviewed | 22 | Three software adoptions, three software rejections and sixteen study reviews |
| Assessment mismatch | 16 | The current `premises` and `read_policy` differ from the earlier software assessment. All remain unresolved. |
| Checker source mismatch | 12 | The original planner identity differs. Review with its matching SDK implementation. |
| Source required | 33 | The installed package identifies these study formats and returns a guide. The study reader remains in source. |

I also called the prior installed readers directly for the 49 archives
with a common installed path. All agreed, including refusals. The result
digest covers sorted compact JSON after removing only the current
native assessor identity from `assessment`. The saved identity, identity
comparison, both decisions, obligations and costs remain. The new
installed direct Lift reader checks 71 direct trajectories
from the [earlier source example](../../../examples/qualification/lift_threshold/README.md).
It deliberately omits the separate search proof.

The [clamp example](../../QUICKSTART.md#run-a-change-that-fails-confirmation)
exercises the two-stage command. Use `nisayon discover --json` for the
matching study guides and prerequisites. The installation diagnostic
reports declared entry points and top-level distribution versions.
Use `uv pip check` for dependency consistency. A matching version alone
cannot establish that an optional simulator runs.

## What I tested outside the checkout

I installed the same wheel on CPython 3.12.13 and 3.13.14 on macOS
14.4 arm64. Both installations passed the [installed workflow](../../../scripts/verify_installed_sdk.py),
the compatibility replay above and the help checks for qualification
and evaluation. The base installation can open evaluator help without
NumPy. The numeric controls request the `records` extra. I ran that
profile on 3.12. All 26 cases passed and the revised conventional
implementation agreed on all 26.

I transferred five files between the installations in both directions.
Each recipient recovered the clamp rejection from the protocol, receipt,
reservation record and two stage packets. The producing project was
unavailable. Seven changes in each direction tested omission, substitution,
reservation mismatch and a false claim of success. Ten reviews refused
the inputs and four returned unresolved. None adopted the change.
These cases check consistency under the recorded protocol. They do
not establish that the supplied protocol itself is trustworthy.

I also ran the source guides for the 33 archives that require them.
The installation record lists the arguments and output hashes for 27
invocations of `python -m examples.qualification.<module>`. Some commands
read a whole study. Successful source review does not add coverage to
the installed readers.

The two marked packages pass the valid consumer example with mypy
2.4.1 in strict mode. The negative example produces four argument errors
on each installation. Both examples are in the record. A separate
source check still reports seven diagnostics in `qualification/models.py`
and `qualification/bundle.py`, the two files bound by the slider evaluator.
Changing those files requires an explicit compatibility decision.

## Design references

[Inspect's log interface](https://inspect.aisi.org.uk/eval-logs.html)
separates metadata access from full log reading. Here identification
still verifies every member. I use the [Python typing specification](https://typing.python.org/en/latest/spec/distributing.html)
to mark only qualification and review, the [packaging guide](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)
for optional dependencies and [distribution metadata](https://docs.python.org/3.12/library/importlib.metadata.html)
for the installed profile. The comparison measures compatibility.
It establishes no reduction in complete owner effort and no physical
validation.
