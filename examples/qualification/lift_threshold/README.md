# Check a proposed change to a Lift command stream

The task is to send fewer updates without losing any lift or making
one later or more expensive in sends. Three exposed resets suffice
to show why separate pair tests can mislead. [Read the evidence](../../../docs/experiments/results/lift-threshold-2026-12-14/README.md).

## Check a packet with the installed SDK

The [0.3.0rc5 source build](../../../docs/reviews/sdk-discovery-2026-12-14/README.md)
includes the direct observation reader. The following commands use
retained evidence. To repeat the original panel producer, use the
[0.3.0rc4 revision](https://github.com/manfromnowhere143/nisayon/tree/54036627079d6c429a36c77fc464086c84d40b7d).
Its writer checks the exact dependency lock.

```sh
D=docs/experiments/results/lift-threshold-2026-12-14
uv run --frozen nisayon review "$D/observation.nisayon.zip" \
  --sha256 cd8ad0d072a398195e8f611555d0db11fb81119feb271c85b80ae4921bf2512e \
  --reading 0.2 --error 0.04
```

## Check a rule frozen before the next lifts

Use the [0.3.0rc4 installation and results](../../../docs/experiments/results/lift-sender-2026-12-14/README.md)
for the new comparison. The first command reviews the original
two panels. The second also checks the quota and the two witness pairs.

```sh
D=docs/experiments/results/lift-sender-2026-12-14
uv run --frozen python -m nisayon.engine.lift_panels "$D" --sha256 ba85fdcc504ab7ff1e9325cc78e104d1ee9808a85874c6a82055057139e723be
uv run --frozen python -m nisayon.engine.lift_budget "$D" --sha256 5bf6c1d78babac96ebbe6fa35fd96d719a97c9cffc172d2e419c47c9071e964e
```

A successful review reproduces the rejection. For the original
simulator commands and the historical rc3 wheel below, use the
[original source](https://github.com/manfromnowhere143/nisayon/tree/af073da726464853270365c5226e21aa4bf7521a).
The old sender freezes its native dependency lock. The current
readers can still review its original evidence.

## Review one observation

For a separate [decision about an inaccurate copy of the first command](../../../docs/experiments/results/lift-threshold-2026-12-14/ORDER.md)
use the following from the source root.

```sh
D=docs/experiments/results/lift-threshold-2026-12-14
H=cd8ad0d072a398195e8f611555d0db11fb81119feb271c85b80ae4921bf2512e
M=examples.qualification.lift_threshold
uv run --frozen python -m "$M.decision" "$D/observation.nisayon.zip" --sha256 "$H"
uv run --frozen python -m "$M.decision" "$D/observation.nisayon.zip" --sha256 "$H" --reading 0.2 --error 0.04
```

The first command checks the boundary on 32 exposed resets using
only the 71 direct trials. The second checks one reading. It should
find three possible resets and return 0.023789018392562866. A valid
review can also return `unresolved`, `incompatible_reading` or
`no_common_setting`. Exit status alone cannot tell them apart.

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

Check both digests against the current [installation record](../../../docs/experiments/results/lift-threshold-2026-12-14/INSTALL.md) before continuing.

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

### Send the bounded observation check to another reader

This copying procedure uses the historical 0.3.0rc3 checkout and its
matching wheel. Current source calls the installed direct reader above.
From the source root, with `T`, `D` and `P` from the wheel instructions,
copy them and the single additional packet to the empty recipient
directory. Use a trusted pin from outside the packet.

```sh
mkdir "$T/case"
cp examples/qualification/lift_threshold/decision.py examples/qualification/lift_threshold/ordinary.py "$D/observation.nisayon.zip" "$T/case/"
cd "$T"
"$P" -m case.decision case/observation.nisayon.zip --sha256 cd8ad0d072a398195e8f611555d0db11fb81119feb271c85b80ae4921bf2512e
```

The recipient recomputes the direct result under the recorded
capture premises. This route omits search accounting. To check the
entire search, run `uv run --frozen python -m examples.qualification.lift_threshold.observation "$D/observation.nisayon.zip" --sha256 "$H"`
from the source root, with `H` from the observation section.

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

To rerun the observation study from that source environment and the
original five packets, use a new output path. The previous simulation
phases do not need to run again.

```sh
D=docs/experiments/results/lift-threshold-2026-12-14
M=examples.qualification.lift_threshold
for phase in discover edges confirm; do
    "$P" -m "$M.run_exclusion" "$phase" "$T/observation" --observation --assets "$T/assets" || exit 1
done
"$P" -m "$M.observation" "$T/observation.nisayon.zip" --export "$T/observation" --prior "$D"
```

Use an editable source installation for acquisition. The executor
reads the Git identity. The study pins its task, policy, control,
model and dependency versions. All new phases must share one runtime
record. A changed installation must reproduce every path needed in
the direct calculation, including the controls. A disagreement
invalidates transfer. Retain partial directories on failure.
