# Review from a clean environment

I built [0.3.0rc2 from source](https://github.com/manfromnowhere143/nisayon/tree/a28d10767cd1e2d5f159cddb334eafc0156b6b58)
on macOS 14.4 arm64 with uv 0.11.28. The [source and installed commands](../../../../examples/qualification/planar_reference/README.md)
use an isolated wheel and a locked dependency export. The same wheel
passed on CPython 3.12.13 and 3.13.14. This is a source candidate.
The hosted v0.2.0 wheel predates this review.

| File | SHA-256 |
| --- | --- |
| `nisayon_workspace-0.3.0rc2-py3-none-any.whl` (754,099 bytes) | `7e60fe384ad9673f027097891fc678ffd5c1bd45c107b831bcffb284979158b4` |
| [Lock](../../../../uv.lock) | `71246a56b144ea985a70b93bdf570fe5e95645fd755a2d448f18ba21c65fcc43` |
| Runtime export without the two uv header lines | `7bf929847e2e62cae8f12f7017db70c6e1867e01481c5820fc7763d28390535a` |
| [Illustrated input](left12.json) | `0aa892948456674ea15bf7108b7ba3118e21d0b553e4c55b609cb60a530f9676` |
| [Certificate](proof.json) | `6450cb1ad69d6e4c378c75fc8d1d45f7d79959a127aaaf722d2344b774adf1c4` |
| [Earlier drive packet](../g1-observation-2026-12-14/pair.nisayon.zip) | `b316d9d7cc8abfadd08dd07e9c2a71815a7685abd18ed86f25e00095afb7a263` |

The [receipts](verification.json) record two clean installations,
175 package and entry-point files compared to the wheel and 14 SDK and CLI calls per
interpreter. Solving and verifying the stored example produced the
same report. The command exited 1 with `violated`,
`no_common_translation` and physical decision `unresolved`. This
is the expected outcome for this illustration.

## Check the proof with no search or site packages

This additional check needs the local wheel and three data files.
The recipient script removes access to the optimizer in its own
process and verifies the supplied certificate. It also checks the
earlier packet and refuses nine alterations, including a new contract,
a missing support member and an invented deployment verdict.

Run from the source root with a trusted checkout. Verify the wheel
digest above before extracting or running its code.

```sh
D=docs/experiments/results/planar-reference-2026-12-14
T=$(mktemp -d)
uv build --wheel --out-dir "$T/dist"
W="$T/dist/nisayon_workspace-0.3.0rc2-py3-none-any.whl"
openssl dgst -sha256 "$W"
```

After checking the digest, continue in the same shell.

```sh
cp "$D/left12.json" "$D/proof.json" "$D/../g1-observation-2026-12-14/pair.nisayon.zip" "$T/"
cp examples/qualification/planar_reference/recipient_check.py "$T/"
uv venv --python 3.12 "$T/recipient"
P="$T/recipient/bin/python"
cd "$T"
"$P" -I -S -m zipfile -e "$W" unpacked
"$P" -I -S recipient_check.py
```

The printed record includes `search_available: false`, the refusal
reasons and `opposed_outcomes` for the earlier study. No camera tools,
original calibration code, source tree, solver call or third-party
packages participate in that check. The proof assumes the supplied
coordinates and bounds. It cannot verify their physical accuracy.

## Verify all 96 decisions outside the checkout

For the full check, insert the following two lines **before**
`cd "$T"` in the preceding instructions. This generates the 96 inputs
and reports and checks the index against the published bytes. Cost
measurements are separate.

```sh
uv run --frozen python -m examples.qualification.planar_reference.study --out "$T/blocks"
cmp "$T/blocks/results.json" "$D/results.json"
```

After extraction, run from the recipient directory with the same
interpreter. Keep the trusted index separate from any new report.

```sh
"$P" -I -S - <<'PY'
import hashlib, json, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path("unpacked").resolve()))
from nisayon.instrumentation import _disks
from nisayon.instrumentation.planar import verify_planar

del _disks.minimum_power_support
folder = Path("blocks")
cases = json.loads((folder / "results.json").read_bytes())["cases"]
counts = Counter()
assert len(cases) == 96
for name, item in cases.items():
    raw = (folder / f"{name}.json").read_bytes()
    report = (folder / f"{name}.report.json").read_bytes()
    assert hashlib.sha256(report).hexdigest() == item["report_sha256"]
    result = verify_planar(
        raw, report,
        contract_sha256=item["contract_sha256"],
        capture_sha256=item["capture_sha256"],
    )
    assert result["physical_decision"] == "unresolved"
    assert result["status"] == item["nisayon"] == item["ordinary"]
    counts[result["status"]] += 1
print(counts)
PY
```

Both interpreter versions returned 9 within bounds, 36 violated and
51 unresolved. The 96 decisions reuse images across models, limits
and grouped checks. They are not independent physical trials.

## Regression checks

The first base run stopped during collection. Three existing tests
could not import source examples from the clean worktree. I added the
repository root to the pytest import path and reran the gate. The
installed checks above run outside the checkout with isolated Python.
Their imports do not depend on the test configuration.

The base run started at [the corrected import configuration](https://github.com/manfromnowhere143/nisayon/commit/f63cf8f5c20757023c38b69bd7fe31e44c870954)
and finished with 3,216 passed and 126 skipped. The separate native
gate passed 282 tests. The follow-up added one regression after the
base run started. I ran all 140 instrumentation tests on the expanded
set, verified the OpenCV supplement in its own environment, and checked
formatting, lint, local documentation links and the engineering
register. These test counts overlap. The register passes its structural
check. Engineering qualification remains incomplete.

The final wheel differs from the initial local candidate only in
`METADATA` and `RECORD` after the README update. I repeated the
installation and recipient checks on the final digest above.
There was no hosted CI run, binary upload or hardware session.
