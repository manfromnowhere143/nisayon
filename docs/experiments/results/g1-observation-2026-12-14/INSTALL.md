# Inspect 0.3.0rc1 from outside the project

I built the [candidate source](https://github.com/manfromnowhere143/nisayon/tree/a3512899e7e200ae7df4788054f51fba062ca5cb)
on macOS 14.4 arm64 with uv 0.11.28. I compared the package
payload and README with the source and tested the same wheel in two
clean environments. The [receipts](verification.json) bind the source,
wheel, input files, observations and results. This is a source
candidate. The hosted v0.2.0 prerelease remains unchanged.

| Item | Identity |
| --- | --- |
| Wheel | `nisayon_workspace-0.3.0rc1-py3-none-any.whl`, 748,146 bytes |
| Wheel SHA-256 | `8b88aaa3d06d6e716ae6f3b8e064407c169ef672327888e2ca9d0a1893e0f261` |
| [Paired record](pair.nisayon.zip) SHA-256 | `b316d9d7cc8abfadd08dd07e9c2a71815a7685abd18ed86f25e00095afb7a263` |
| [Full source comparison](comparison.json) | 19 exposed histories under 11 observation conditions |
| [Supplement](balance.nisayon.zip) | 11 new G1 simulations, 110 force readings |

## One recipient check

From the checkout use the [source comparison](README.md#check-one-record-first)
or [install and prepare the records](../../../../examples/qualification/g1_observation/README.md).
After installation a recipient only needs this packet, the trusted
digest and the matching reader. With the candidate environment active
and the downloaded packet in the current directory, run

```sh
python -I -m nisayon.instrumentation.drive inspect pair.nisayon.zip \
  --sha256 b316d9d7cc8abfadd08dd07e9c2a71815a7685abd18ed86f25e00095afb7a263
```

Expected output includes `opposed_outcomes`. The fall corresponds to
losses in 1, 2, 5, 6 and 7. The completion corresponds to 1, 3, 4, 5
and 8. The first distinguishing timestamp under exact calibration is
6,665,000,000 ns. That is **5 ms into this hold**.

## Rebuild the checks

Run from the candidate source with Python 3.12 or 3.13 and a new
temporary directory. I used cached dependencies with uv offline.
The version follows the [Python packaging convention](https://packaging.python.org/en/latest/specifications/version-specifiers/).
For the second interpreter I substituted `3.13` in the environment step.

```sh
ROOT=$PWD
T=$(mktemp -d)
uv build --wheel --out-dir "$T/dist"
uv export --frozen --no-dev --no-emit-project --format requirements-txt --output-file "$T/runtime.txt" > /dev/null
W="$T/dist/nisayon_workspace-0.3.0rc1-py3-none-any.whl"
openssl dgst -sha256 "$W"
uv venv --python 3.12 "$T/venv"
P="$T/venv/bin/python"
uv pip sync --python "$P" --require-hashes "$T/runtime.txt"
uv pip install --python "$P" --no-deps "$W"
uv pip check --python "$P"
cd "$T"
"$P" -I "$ROOT/scripts/verify_installed_sdk.py" --wheel "$W" --out "$T/proof"
"$P" -I -m nisayon.instrumentation.drive example inputs
```

Check the wheel digest before proceeding. Run the
[review and export commands](../../../../examples/qualification/g1_observation/README.md#review-and-export)
from the temporary directory. The six packets matched byte for byte
across the installations. I moved the inputs out of the way and
checked each packet in a new process. I also copied only packet bytes,
pins and the wheel into a clean directory. With site imports disabled
and no simulator, solver, examples, NumPy or MCP package visible, the
reader recomputed the six reports exactly.

The [additional audit](advice.py.txt) uses the unpacked candidate
and the source example's separate clock enumeration. From the temporary
directory use the **current** study directory as `STUDY`. The audit
file accompanies this receipt, added after the wheel source was frozen.

```sh
STUDY="$ROOT/docs/experiments/results/g1-observation-2026-12-14"
"$P" -I -S -m zipfile -e "$W" unpacked
"$P" -I -S "$STUDY/advice.py.txt" "$ROOT"
```

The audit enumerates 256 possible binary words for the two opposed pairs,
three marker widths, zero or one inversion, and either no initial reading
or one of eight readings at either value. Among 204 constructed cases,
22 supported, 21 rejected and four were inconsistent. Of 157 unresolved
cases, 103 had a separating subset and 54 admitted a common complete word.
The audit tested 14,208 subsets across the separable cases and checked
the returned collisions. This is a development check of the algorithm.

## What I measured

| Local installation | Files compared | Existing SDK and CLI calls | Environment / locked dependencies / wheel, s | Prepare six files, s |
| --- | ---: | ---: | ---: | ---: |
| CPython 3.12.13 | 173 | 14 | 0.01 / 0.09 / 0.06 | 0.11 |
| CPython 3.13.14 | 173 | 14 | 0.01 / 0.07 / 0.02 | 0.07 |

The wheel build took 0.09 s. The [existing verifier](../../../../scripts/verify_installed_sdk.py)
took 19.78 s and 18.69 s respectively, including its software
execution, negative controls and recipient checks. Local cached
installation excludes a clean network download and acquiring Python.

On 3.12 the paired record cost 87.30 ms for a new process to review,
90.64 ms for a separate invocation with export and 85.18 ms for
a new recipient process to inspect. The median of five calls in one
process was 1.85 ms for review and 2.10 ms for archive inspection.
These are separate measurements under concurrent load. Export includes
verification. Never add those nested operations as separate work.
Human setup, independent review time, physical capture, sensor
qualification and complete owner cost remain unknown.

## Compatibility and limits

The candidate's existing Python reader verified the tagged
[software adoption](../sdk-readiness-2026-10-25/accepted.nisayon.zip)
and [rejection](../sdk-readiness-2026-10-25/rejected.nisayon.zip)
packets. Both deployment decisions stayed unresolved. It also
checked the [retained slider campaign](../verified-prefix-2026-12-14/installed/installed.nisayon.zip)
and refused a different checkpoint. Directly importing a compressed wheel
failed for the old software reader because it opens source files to
identify the tool. Installing or unpacking the wheel preserved that
behavior and allowed both reviews. No change to the old reader was needed.

The original G1 reader reproduced the full 60-trial report with SHA-256
`4e8065663698024fb70e11718f2ddf9374e674b51d8d426baa1e96774b4dab2b`
using the candidate package and the study files. I checked 315 focused
tests and 282 tests in the separate native profile. These sets overlap
with the broader local checks. The first base run exhausted temporary
space during a historical fixture copy. I retained its error record
and verified the evidence before freeing scratch space and restarting.
The complete `make check-base` rerun passed 3,178 tests and skipped 126,
including optional tensor, simulator and local-store cases. The separate
native run exercised its locked MuJoCo profile. I checked the 475 public
documents for local targets and code fences and rendered the changed
architecture diagram. The test counts are local and overlap across gates.
No installation here establishes Linux compatibility, a target timing
guarantee, an independent owner trial or physical qualification.
