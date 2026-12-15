# Decision experiments

Start at the repository root with a matching source install. These are
source examples for an offline custodian. All files in [demo](demo/) are
synthetic. The [study record](../../../docs/reviews/decision-2026-12-15/README.md)
distinguishes the completed software checks from the two proposed studies.

## Reproduce the software comparison

```sh
uv sync --frozen --no-dev --python 3.12
PY="$PWD/.venv/bin/python"
E="$PWD/examples/qualification/decision_review"
D=$(mktemp -d)
"$PY" -I "$E/controls.py" produce "$D/inputs"
"$PY" -I "$E/controls.py" compare "$D/inputs"
```

`produce` runs the three published normalization examples. It moves the
owner folder aside and constructs eleven controls from copies of the
transport records. Repetitions include local runtime and source identities,
so expect new bytes. The supplied digests simulate an independent channel.
In `compare` each arm must match all fourteen answers. The [historical
comparison](../../../docs/reviews/decision-2026-12-15/historical.json)
used a producer and direct reader at 0.3.0rc5. To repeat it, run the
same `produce` and `direct` commands with that installed version and
a fresh directory, then `compare` with this version on those exact inputs.

## Exercise the private allocation procedure

```sh
ROSTER="$E/demo/roster.json"
PLAN=$("$PY" -I "$E/trial.py" commit "$ROSTER")
DRAW=$("$PY" -I "$E/trial.py" allocate "$ROSTER" "$D/blank" --pin "$PLAN")
"$PY" -I "$E/trial.py" score "$ROSTER" "$D/blank" --pin "$DRAW"
```

The blank exercise must return `incomplete` with 192 missing entries and
no test. The shell variables only demonstrate the sequence. A real
custodian must publish or escrow each commitment independently before
the next step. Commitments use `nisayon.engine.io.digest` of decoded
records. Artifact pins inside them use SHA-256 of the file bytes.

1. Choose the [owner comparison](../../../docs/reviews/decision-2026-12-15/NATIVE.md)
   with `baseline=native`, or separately the [interface experiment](../../../docs/reviews/decision-2026-12-15/DESIGN.md)
   with `baseline=direct`. Use new participants and work for each. Start from
   the structure in `demo/roster.json` and replace every placeholder.
   Set `kind` to `prospective` only for an actual enrollment. Freeze the
   protocol, screening, prior exposure, matching and decline log, time
   source, approved case families, privately adjudicated key and two guides.
   Use random opaque IDs of 8 to 32 lowercase letters and digits.
2. Each `delivery` identifies a complete file manifest, the actual top-level
   artifact and the digest given to the participant. The custodian checks
   those bytes and semantic parity. A planned bad digest requires refusal.
   Both [direct](direct.md) and [receipt](receipt.md) guides take identical
   records in the interface study. For native, use an owner-approved native
   guide and equivalent evidence. Record all preparation costs. An owner
   guide cannot be synthesized from an arbitrary example here.
3. Execute `allocate` once into a new private directory after plan commitment.
   Escrow the draw before distribution. Keep the plan, key and draw away from
   reviewers. No adjudicator should see the allocation. Give each reviewer
   only their worksheet, matching guide and their evidence in the assigned
   order. An independent observer seals timed first answers before feedback.
   Retain the command and assistance log, with later recovery separately.
4. Place sealed worksheet copies under `responses/REVIEWER.json` in the
   draw directory. Preserve every field except `first`. For each observed
   case, replace `null` with a record of this form. The digest here is
   illustrative.

```json
{
  "answer": "unresolved",
  "approve_deployment": false,
  "assisted": false,
  "elapsed_ms": 85300,
  "verified_ms": 80000,
  "wrong_reader_attempts": 0,
  "log": "0000000000000000000000000000000000000000000000000000000000000000"
}
```

Use `null` for `verified_ms` if no verified result preceded the first
answer. A timeout takes exactly 600000 ms and the label `timeout`.
An absent answer stays `null`. Verify sealed response and log identities
before scoring, compare the returned `responses` digest to the independently
held set, and retain order, deviations, setup, recovery and
[owner costs](../owner_effort/README.md). The scorer cannot establish
independence, honesty, eligibility, the absence of prior draws or custody.
The visible interface precludes blinding reviewers to the operation.

## Exercise the camera comparison

```sh
C="$E/demo"
A=$("$PY" -I "$E/camera.py" commit "$C/plan.json")
S=$("$PY" -I "$E/camera.py" select "$C/plan.json" "$C/calibration.json" --pin "$A")
B=$(printf '%s' "$S" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["pin"])')
F=$("$PY" -I "$E/camera.py" freeze "$C/plan.json" "$C/calibration.json" "$C/predictions.json" --pin "$B")
"$PY" -I "$E/camera.py" score "$C/plan.json" "$C/calibration.json" "$C/predictions.json" "$C/references.json" --pin "$F"
```

The synthetic fixture deliberately favors the constrained fit. [Tests](../../../tests/qualification/test_camera_decisions.py)
also force a loss, ambiguous references and invalid observations. For real
acquisition replace all demo inputs and keep independent commitments.

* Before acquisition, bind the task polygon and physical frame, optical
  support, visibility and detector rules, model families, tie order,
  reference device and simultaneous error budget. Fix the tolerance in
  integer micrometres. The schedule must assign the same training images,
  validation points per view, test poses, exposure, session blocks, compute
  limits and all failure accounting. Use a separate stable displacement
  reference with independently established uncertainty and traceability.
  Preserve failed capture records as distinct scheduled attempts.
* Fit Brown 4, a constrained model and the declared flexible model on the
  common training set. Retain the exact fits, validation observations and
  certificates. A `unique` certificate must establish one usable inverse
  across the entire specified region and optical support, including
  boundaries and numerical uncertainty. A finite grid alone cannot do so.
  An unproved claim is `unknown`. A demonstrated failure is `invalid`.
  These are externally checked premises. This scorer does no lens fitting.
* For each validation view supply the sum of squared two-axis reprojection
  residuals on the same point list in fixed integer subpixel units, after the
  frozen rounding rule. Equal denominators make the sum rank exactly like
  RMS on these recorded inputs. A failed detection is `null` and prevents
  ranking that fit. Ties use Brown 4, constrained, then flexible. Keep both
  fixed arms even if neither selector chooses them.
* Freeze selection before acquiring the test set. Preserve one prediction
  per scheduled test and fit with the raw record digest. Use simultaneous
  nonnegative bounds for absolute displacement. Failed or missing readings
  require explicit status and two null bounds. Freeze the prediction digest
  before the independent reference is opened. Log field time, computation,
  repeated detections and adjudication separately. Distinct file hashes
  alone cannot establish fresh physical trials.
* Report every assignment, correct, wrong, false accept, unresolved reading
  and unknown reference. The additional sensitivity check requires at least
  one correct region decision and the count rule under **every** binary
  completion of unknown references. It computes each worst paired difference
  by summing per-trial extrema. Both methods share the same true value on
  each trial. No distribution or independence of measurement errors is
  needed for that bound. Keep the count rule and this stricter check separate.
