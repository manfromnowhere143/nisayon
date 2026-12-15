# Verification commands and identities

Run the [single command](README.md#reproduce-the-tables) on the published
checkout to reproduce the numerical results from archived raw outcomes.
A full clone supplies the public baseline for the requirements inventory.
It uses temporary, noneditable installations. It never launches a robot,
reads a private seed file or reruns a trained model.

## Execution record

The following are the executed commands with local paths replaced by
variables. `BASE`, `PRODUCER` and `CANDIDATE` denote separate clean
checkouts at the following commits. `OUT` denotes a new private output
directory. `POLICY` is a locally permitted checkpoint whose SHA-256 is
bound in [registration.json](registration.json).

| Identity | Git object |
|---|---|
| Baseline | `2e5dea2d4f4322b26961f3882e2b6d99b58db068` |
| Capture | `9b526fe35c5bd0c23dec6d9a183d673318d98a8f` |
| Registration | `cae04bf7dbdd43480da34aac7d7a3a37b493e524` |
| Local annotated tag object | `93f3dea09b45f120be1ff3ccf5a61e5895f8adb3` |
| Installed reader correction | `377ee4ef3e1a9d3a8f12ccbfc68008fa5972a5a7` |
| Tested runtime and development tables | `50a976060e87986b352f4921fe8c128e9841ba86` |

```sh
cd "$BASE"
uv sync --offline --frozen --no-editable --python 3.12
.venv/bin/python -I -m pytest -ra --tb=short
UV_PROJECT_ENVIRONMENT="$OUT/sim" uv sync --offline --frozen --no-editable --extra simulation --no-dev --python 3.12
cd "$PRODUCER"
S="$OUT/sim/bin"
SEEDS=docs/reviews/verification-2026-12-15/dev-seeds.json
"$S/nisayon" run --label n115-pilot --timeout 800 -- "$S/python" -I experiments/fixed_weight/capture.py "$POLICY" "$SEEDS" "$OUT/pilot" --phase pilot --workers 4
# Registration and local annotation intervened here.
"$S/nisayon" run --label n115-development --timeout 2250 -- "$S/python" -I experiments/fixed_weight/capture.py "$POLICY" "$SEEDS" "$OUT/development" --phase development --workers 4
```

The [command records](runs.json) include clocks and log hashes. The early
operating run invoked `study(3)` in an isolated installed interpreter.
The [replication script](../../../experiments/fixed_weight/replicate.sh)
recalculates that table under the committed source. Per-run wall time and
gzip timestamps change on recapture. Preserve the old archives. To compare
a fresh run, use the seed, block, variant, initial state, trajectory digest
and measured heights. Installation does not include the policy.

```sh
cd "$CANDIDATE"
uv sync --offline --frozen --no-editable --python 3.12
.venv/bin/python -I -m pytest -ra --tb=short
UV_PROJECT_ENVIRONMENT="$OUT/native" uv sync --offline --frozen --no-editable --python 3.12 --group native
"$OUT/native/bin/python" -I -m pytest -ra --tb=short tests/test_lab_contact.py tests/qualification/test_native*.py
"$OUT/native/bin/python" -I -m pytest -ra --tb=short tests/engine/test_{succession,succession_session}.py
UV_PROJECT_ENVIRONMENT="$OUT/audit" uv sync --offline --frozen --no-editable --python 3.12 --extra simulation
"$OUT/audit/bin/python" -I -m pytest -ra --tb=short tests/engine/test_{a1_runtime_assessor_integration,controller_target,freeze_a1_training_contract,lift_boundary,processor_case,rtc_followthrough_probe,rtc_snapshot_probe,run_a1_runtime,run_a1_training_pilot}.py tests/evaluation/test_evaluation_{a1_pilot_assessor,a1_runtime_assessor,processor_reference}.py
```

The original raw-store test was run separately with the installed candidate
on the byte-identical test in the checkout owning the store. No store
was copied into the public clone. The repository's own suite includes
test doubles and injected failure paths. Study acquisition, SDK routing
and the comparator packages used their installed implementations.

The candidate lock is `de26ac79e7e0c91f9d7a114d0f6c01764e9051c9edbf01a70bb898be5dc83bf5`.
The prior lock is recorded in the registration. Source identity and
hashes identify the material used. They confer no independent custody.

## Installed results

The [check record](checks.json) binds the wheel, source and reports.
The clean baseline finished with 3,401 passes, 15 failures and 126
skips in 860.35 seconds. The corrected installation completed **3,427
passes, 126 skips and zero failures** in 820.30 seconds. The 11 additional
tests include the retained counterexamples. The base profile skipped 51
CPU tensor probes, 32 MuJoCo imports, 21 torch imports, 14 native contact
tests, five simulation requirements and one each for robomimic, robosuite
and an absent raw store.

Supplementary runs completed 225 native tests, 46 native succession
tests, 149 simulation tests and one original-store test. These selections
overlap the base suite. They cannot be added to its count. The
[anomaly ledger](anomalies.json) records the first mixed-profile attempt
and every skipped category. The focused run passed 107 tests. On Python
3.12.13 and 3.13.14, 83 archived packet dispositions and 70 inventory
obligations were unchanged. The candidate kept the same 13 coverage
answers. The Lift v3 reader still required the original execution store
for its positive result. These are compatibility checks.

The complete replication command on the pinned checkout took 105.58
seconds elapsed using the cached packages and pinned source. The
arithmetic audit recomputed 183,000 cuts including the first eligible
counts and their predecessors. No controller, hosted tag, release or
automation was changed by this study.
