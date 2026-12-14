# Check a proposed change to a Lift command stream

The task is to send fewer updates without losing any lift or making
one later or more expensive in sends. Three exposed resets suffice
to show why separate pair tests can mislead. [Read the evidence](../../../docs/experiments/results/lift-threshold-2026-12-14/README.md).

## From a checkout

Use Python 3.12 or 3.13 and uv. From the repository root run

```sh
uv run --frozen python -m examples.qualification.lift_threshold.check
```

This reads five archives, checks all 488 simulated episodes and
compares the engine with [a separate script](ordinary.py). Add
`--json` for the chosen setting, per-pair witnesses, delays and lost
and gained resets. The detailed [primary reader](../../../src/nisayon/engine/lift_regions.py)
also exposes the entire partition on each initial reset.

```sh
D=docs/experiments/results/lift-threshold-2026-12-14
uv run --frozen python -m nisayon.engine.lift_regions "$D/lift.nisayon.zip" \
  --sha256 f1d7a990a04b66c30b694dc5cec80ab6b0adc093cce707cc2a989246208f3770
```

## From an installed wheel without the producer

The [installation record](../../../docs/experiments/results/lift-threshold-2026-12-14/INSTALL.md)
identifies the tested 0.3.0rc3 source candidate. Use a trusted checkout
of that revision, the locked runtime and a fresh directory. This
operation is absent from the hosted v0.2.0 wheel.

```sh
T=$(mktemp -d)
D=docs/experiments/results/lift-threshold-2026-12-14
uv build --wheel --out-dir "$T/dist"
uv export --no-header --frozen --no-dev --no-emit-project --format requirements-txt --output-file "$T/runtime.txt" > /dev/null
W="$T/dist/nisayon_workspace-0.3.0rc3-py3-none-any.whl"
openssl dgst -sha256 "$W" "$T/runtime.txt"
```

Check both digests against the installation record before continuing.

```sh
uv venv --python 3.12 "$T/env"
P="$T/env/bin/python"
uv pip sync --python "$P" --require-hashes "$T/runtime.txt"
uv pip install --python "$P" --no-deps "$W"
uv pip check --python "$P"
mkdir "$T/evidence"
for p in transfer exclusion delay triple; do
    cp "$D/$p.nisayon.zip" "$T/evidence/"
done
cd "$T"
"$P" -I -m nisayon.engine.lift_conflict evidence \
  --sha256 059991e57700616baca6aa34111fdc5e3bde994fb815e0172d03b7e748197c3c
```

The recipient needs the reader, these four files and the trusted
final digest. The last archive binds the preceding one, back to the
transfer records. The reader verifies the supplied interval cover
and its lower bound without invoking the search. It recomputes the
violations, reset comparisons and pair witnesses. It does not assess
the original selection, complete costs, freshness or whether the
producer faithfully captured the simulated state. Use the full
source review for the first three questions.

The expected report includes `each_pair_passes_separately: true`,
`joint_even_if_delay_allowed: infeasible`, `minimum_cover_size: 38`
and `deployment_decision: unresolved`. Exit 0 means the review ran.
Exit 2 means invalid invocation or unusable evidence. The pair
witnesses use different thresholds.

## Compute one interval

```python
from nisayon.engine.action_regions import check_path

q = [[0.0] * 7, [0.25] * 7, [0.5] * 7, [1.0] * 7]
issued = [q[0], q[0], q[2], q[3]]
region = check_path(q, issued, [True, False, True, True], threshold=0.25)
assert region.first == 0.25
assert region.next_threshold == 0.5
```

This constructed prefix constrains the setting to [0.25, 0.5).
The third call is a mandatory refresh. Equal send histories imply
the same future only under the [declared assumptions](../../../docs/experiments/results/lift-threshold-2026-12-14/DESIGN.md).
A path prefix alone says nothing about eventual completion.

## Execute new simulator runs

Return to the source root. Use the original [model source and terms](../../../docs/experiments/ASSETS.md).
The historical stack needs its own environment, separate from the
native software checks. Weights are external. The preparation command
downloads the checkpoint only if absent and checks the pinned digest.

```sh
T=$(mktemp -d)
UV_PROJECT_ENVIRONMENT="$T/lift" uv sync --frozen --extra simulation
P="$T/lift/bin/python"
"$P" -c 'from pathlib import Path; import sys; from nisayon.engine.assets import prepare_policy; prepare_policy(Path(sys.argv[1]))' "$T/assets"
M=examples.qualification.lift_threshold
"$P" -m "$M.run" "$T/study" --assets "$T/assets" --out "$T/new.nisayon.zip"
```

The last command starts separate discovery, challenge and, when
applicable, selected-setting processes. Use `--export-only` instead of
`--assets "$T/assets"` to package a completed local directory without
running it again. Supply a new archive path. Check any repeat with its
own digest. Fresh processes have new identities and durations.

To repeat the four original arms on already exposed conditions run

```sh
"$P" -m "$M.transfer" repeat "$T/panel" --assets "$T/assets"
"$P" -m "$M.review_transfer" "$T/repeat.nisayon.zip" --export "$T/panel"
```

The subsequent searches depend on the original pinned panel and its
exact runtime identity, including installed distribution records. They
fail closed on a mismatch. They never substitute the repeated panel.
For that original environment the follow-up commands were

```sh
D=docs/experiments/results/lift-threshold-2026-12-14
for phase in discover edges; do
    "$P" -m "$M.run_exclusion" "$phase" "$T/exclusion" --assets "$T/assets"
done
"$P" -m "$M.exclusion" "$T/exclusion.nisayon.zip" --export "$T/exclusion" --transfer "$D/transfer.nisayon.zip"
for phase in discover edges; do
    "$P" -m "$M.run_exclusion" "$phase" "$T/delay" --delay --assets "$T/assets"
done
"$P" -m "$M.delay" "$T/delay.nisayon.zip" --export "$T/delay" --prior "$D"
"$P" -m "$M.run_exclusion" triple "$T/triple" --assets "$T/assets"
"$P" -m "$M.triple" "$T/triple.nisayon.zip" --export "$T/triple" --prior "$D"
```

There was no finite delay witness to challenge. Each follow-up uses
the retained predecessors in `$D`. The fresh output archives are
separate checks. For each exporter replace `--export DIRECTORY` with
`--sha256 DIGEST` to review its archive. An error or a missing trial
blocks a complete review. Keep the attempt and use a new directory.
