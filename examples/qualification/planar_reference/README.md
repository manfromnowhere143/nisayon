# Review a block of planar readings

If one fixture defines the reference for 54 readings, can **one**
offset explain all of them? The reader checks that question, retains
missing attempts and distinguishes a possible fit from a guaranteed
one. Its [camera example](../../../docs/experiments/results/planar-reference-2026-12-14/README.md)
uses image residuals. A robot experiment requires a separately
qualified reference and its own limits.

## Check the proof from source

Use Python 3.12 or 3.13 with uv from the source root.

```sh
D=docs/experiments/results/planar-reference-2026-12-14
uv run --frozen python -m nisayon.instrumentation "$D/left12.json" --kind planar \
  --contract-sha256 a81727a5c72c4be972acf91e23537cdc89d7089e6b80eae9ce7076270a46c62b \
  --capture-sha256 0aa892948456674ea15bf7108b7ba3118e21d0b553e4c55b609cb60a530f9676 \
  --verify-report "$D/proof.json"
```

The printed `status` is `violated`. The reason is
`no_common_translation`. **Exit 1 is expected.** Corners 44, 13 and
20 suffice. In contrast, each pair of disks intersects. Removing
`--verify-report "$D/proof.json"` runs the search from scratch. Add
`--out` and a fresh path to retain a new report. Existing files are
never replaced.

Exit 0 means `within_declared_bounds` for a complete block. Exit 1
includes `violated`, `unresolved` and `invalid`. Exit 2 indicates
an invocation or file error. Inspect the reported status. No result
accepts a physical deployment.

## Use the installed reader

For these exact 0.3.0rc2 commands, use a fresh checkout of the
[recorded revision](https://github.com/manfromnowhere143/nisayon/tree/a28d10767cd1e2d5f159cddb334eafc0156b6b58).
The [installation record](../../../docs/experiments/results/planar-reference-2026-12-14/INSTALL.md)
binds that build. Current source [builds 0.3.0rc5](../../../docs/reviews/sdk-discovery-2026-12-14/README.md)
and retains planar review. The hosted v0.2.0 wheel predates both.
From the pinned checkout run

```sh
D=docs/experiments/results/planar-reference-2026-12-14
T=$(mktemp -d)
uv build --wheel --out-dir "$T/dist"
uv export --no-header --frozen --no-dev --no-emit-project --format requirements-txt --output-file "$T/runtime.txt" > /dev/null
W="$T/dist/nisayon_workspace-0.3.0rc2-py3-none-any.whl"
openssl dgst -sha256 "$W"
```

Verify the wheel against the installation record before continuing.

```sh
uv venv --python 3.12 "$T/venv"
P="$T/venv/bin/python"
uv pip sync --python "$P" --require-hashes "$T/runtime.txt"
uv pip install --python "$P" --no-deps "$W"
uv pip check --python "$P"
cp "$D/left12.json" "$D/proof.json" "$T/"
cd "$T"
"$P" -I - <<'PY'
from pathlib import Path
from nisayon.instrumentation.planar import audit_planar, verify_planar

raw = Path("left12.json").read_bytes()
pins = dict(
    contract_sha256="a81727a5c72c4be972acf91e23537cdc89d7089e6b80eae9ce7076270a46c62b",
    capture_sha256="0aa892948456674ea15bf7108b7ba3118e21d0b553e4c55b609cb60a530f9676",
)
review = verify_planar(raw, Path("proof.json").read_bytes(), **pins)
print(review["status"], review["reason"], review["physical_decision"])
assert review == audit_planar(raw, **pins)
PY
```

This prints `violated no_common_translation unresolved`. The first
call verifies the certificate without invoking the search. The second
solves the geometry again. Both functions raise `ValueError` for
invalid evidence. Keep the expected pins separately. For a new
packet, freeze the plan digest before collecting data. Give the
recipient both pins and the unmodified input file. A recipient can
also check a supplied report without trusting its conclusion.

## Prepare a block

[The original input](../../../docs/experiments/results/planar-reference-2026-12-14/left12.json)
is an example of `nisayon.instrumentation.planar_input.v1`.
Use a single stable frame and a single shared additive translation.
Express both signed components and all radii as integer counts of a
specified unit. For image residuals the convention here is projected
minus detected, right and down positive. For a placement study specify
a physical axis convention, target and independently measured quantity.
Keep localization and final placement separate. Start a new block on
any unqualified change to reference, calibration, frame or configuration.

| Input | Meaning |
| --- | --- |
| `contract.protocol_sha256`, `configuration_sha256` | Frozen method, basis of uncertainty, reference block and actual configuration identities |
| `contract.measurement_identity` | Measurand, unit, frame, method and `calibration_sha256` |
| `contract.shared_radius`, `tolerance` | Bound on one common translation and inclusive radial limit |
| `contract.planned_trials` | 1 to 512 distinct `trial_id` values, each with a nonnegative `local_radius` for that reading |
| `capture.contract_sha256` | Canonical contract digest, also checked against the trusted plan pin |
| `capture.origin` | `recorded`, `retained_image_analysis` or `exposed_control` |
| `capture.attempts` | Per reading, `trial_id`, `raw_sha256`, `status` and signed `xy` pair for observed readings |

Use the [canonical digest](../../../src/nisayon/engine/io.py)
`digest(contract)` for the plan and SHA-256 of the **entire file's
original bytes** for `capture_sha256`. Limit the file to 2 MiB and
each coordinate magnitude or radius to 10¹⁵ unit counts. Use simple
alphanumeric identifiers with optional underscores or hyphens after
the first character, at most 80 characters. Use lowercase hex digests.
For a shared image, identify each source slice by its image digest
and corner index. A renamed trial must retain the same source identity.

Unavailable attempts use `xy: null` with `missing`, `unmeasured`,
`occluded`, `sensor_invalid`, `out_of_distribution` or `abstained`.
Bind the attempt record if no reading exists. Unlisted assignments
are reported as absent. Do not represent missing evidence as a zero
vector. Repeated source identifiers and unplanned readings are invalid.
Pins cannot establish calibration, completeness, distinct acquisition
or the truth of a producer's declaration.

`bounded` includes the declared reference disk, whose support ID is
null. `unrestricted` removes only that disk. Both use the observed
subset. `feasible` means that some realization can pass on that subset.
For a guarantee inspect the overall status, including `unavailable`
and `not_guaranteed`. The [proof and limits](../../../docs/experiments/results/planar-reference-2026-12-14/README.md#how-to-check-a-decision)
explain the exact arithmetic.

## Reproduce the evidence

Return to the source root. These commands need base NumPy only for
the stored projection. They read the original inputs and compare
against the published results. They never run a robot or fit a camera.

```sh
uv run --frozen python -m examples.qualification.planar_reference.study
uv run --frozen python -m examples.qualification.planar_reference.sensitivity
uv run --frozen python -m examples.qualification.planar_reference.witness
uv run --frozen python -m examples.qualification.planar_reference.contamination
uv run --frozen pytest tests/instrumentation/test_planar.py
```

With `--out` and a new directory the study writes each case, proof
and timing. The witness writes the illustrated packet and figure.
The sensitivity calculation accepts a new output file. Absolute
timings vary. The [original license and image provenance](../../../experiments/camera_calibration01/THIRD_PARTY.md)
remain in force.

## Optional OpenCV check

The separate OpenCV 5 lock is needed only for the
[numerical comparison](../../../docs/experiments/results/planar-reference-2026-12-14/README.md#what-a-standard-circle-routine-can-settle).
From the source root, use an empty output directory and a separate
environment for the pinned build. I ran this on macOS arm64.

```sh
T=$(mktemp -d)
uv run --frozen python -m examples.qualification.planar_reference.study --out "$T/cases"
UV_PROJECT_ENVIRONMENT="$T/opencv" uv sync --project experiments/camera_calibration01/opencv5 --frozen
"$T/opencv/bin/python" -I examples/qualification/planar_reference/opencv_check.py \
  "$T/cases" docs/experiments/results/planar-reference-2026-12-14
```

This checks the regenerated input digests, compares 45 nonempty blocks
and checks the stored results. Three empty blocks remain unavailable.
The float results can depend on the library build and platform. To
retain a different build's output, add `--out "$T/opencv.json"` and
compare it with the [original observations](../../../docs/experiments/results/planar-reference-2026-12-14/opencv.json).
