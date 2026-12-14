# Check the Lift result outside the checkout

## Current source with the observation example

I repeated the build after updating the README. Its text is embedded
in the package metadata. The current 0.3.0rc3 wheel is 767,207 bytes
with SHA-256 `789fde36e653c5c34e82b541240eb06d5a3fa0413c1a382ed036f3c4334549d4`.
The only changed wheel members are `METADATA` and `RECORD`. Use this
digest and the unchanged runtime requirements digest below for
the [current commands](../../../../examples/qualification/lift_threshold/README.md).
The earlier build remains identified separately.

The [observation packet](observation.nisayon.zip) is 1,761,369 bytes
with SHA-256 `cd8ad0d072a398195e8f611555d0db11fb81119feb271c85b80ae4921bf2512e`.
The two additional example scripts travel beside the installed SDK.
In separate clean CPython 3.12.13 and 3.13.14 environments I checked
all 179 installed files, 14 SDK and CLI calls, the earlier conflict
report and the [71-trial recipient calculation](ORDER.md). Both gave
the same JSON for the boundary and the reading 0.2 with error 0.04.
Each also reproduced the boundary from an unpacked wheel with site
packages disabled. There is no release tag for this source build.

## Original five-packet installation

I built [0.3.0rc3 from the combined source](https://github.com/manfromnowhere143/nisayon/tree/fca5f60d56d2806306e970158a43f0cc86048c16)
on macOS 14.4 arm64 with uv 0.11.28. The [installation commands](../../../../examples/qualification/lift_threshold/README.md)
use that root, an exact runtime export and a fresh directory.
This is a source candidate. There is no new hosted release.

| Input | SHA-256 |
| --- | --- |
| `nisayon_workspace-0.3.0rc3-py3-none-any.whl` (766,990 bytes) | `870c19b95580dfda25cbf7e164d482fd08a9429351d9cd74345de772a3a25a63` |
| [Lock](../../../../uv.lock) | `52e4f948f593dbe2a23bb2ab0a7403a37866a2ec531939791de7fbe35f49cc04` |
| Runtime requirements without uv headers | `7bf929847e2e62cae8f12f7017db70c6e1867e01481c5820fc7763d28390535a` |
| [Primary study](lift.nisayon.zip) | `f1d7a990a04b66c30b694dc5cec80ab6b0adc093cce707cc2a989246208f3770` |
| [Transfer](transfer.nisayon.zip) | `616ba20f5860f3f1f7a0e8f3a938c5f935b20e6416d35b7b450bd7446118b0f3` |
| [Exclusion](exclusion.nisayon.zip) | `b33f88d9ec8ddb7bab9ec88c55b799dd2f677a271ad758e37ddd026fd939b852` |
| [Delay](delay.nisayon.zip) | `8c360e56cd5aba7d9b2c57c746974d9c1450edeb54d453cb9d6981bb8870bb77` |
| [Triple](triple.nisayon.zip) | `059991e57700616baca6aa34111fdc5e3bde994fb815e0172d03b7e748197c3c` |

## Recipient checks

The [receipts](verification.json) record the following checks.

* CPython 3.12.13 and 3.13.14 each passed `uv pip check` in a separate
  base environment. The [installation test](../../../../scripts/verify_installed_sdk.py)
  compared all 179 package and entry-point files and ran 14 SDK and CLI
  calls on each. The primary and conflict JSON reports matched across
  interpreters. A wrong final pin returned exit 2 and no result.
* With site packages disabled, each interpreter verified the supplied
  conflict from an unpacked wheel with both the cover optimizer and
  primary search removed. The earlier [planar and drive checks](../planar-reference-2026-12-14/INSTALL.md)
  also ran in isolation. All nine planar alterations were refused.
* I replayed the installed sender on 453 recorded threshold paths
  and checked 35 unconditional controls. All 22,984 decisions and
  issued vectors matched. This check consumes recorded proposals.
* One full source read took 3.19 s including nested verification. The
  added comparison and record readback took 0.47 s. A single
  in-process conflict check took 0.16 s on Python 3.12 and 0.15 s on
  Python 3.13. These scopes differ. The short check omits the
  experimental search and campaign history.

To repeat the isolated check, use the installation walkthrough up
to and including `cd "$T"`. With the wheel digest already verified, run

```sh
"$P" -I -m zipfile -e "$W" unpacked
"$P" -I -S - <<'PY'
from pathlib import Path
import importlib.util
import sys

sys.path.insert(0, str(Path("unpacked").resolve()))
for name in ("numpy", "torch", "robosuite", "mujoco", "robomimic", "examples"):
    assert importlib.util.find_spec(name) is None
from nisayon.engine import threshold_cover, lift_regions
del threshold_cover.minimal_cover
del lift_regions._solve
from nisayon.engine import lift_conflict
report = lift_conflict.review(
    Path("evidence"),
    expected_sha256="059991e57700616baca6aa34111fdc5e3bde994fb815e0172d03b7e748197c3c",
)
assert report["each_pair_passes_separately"]
assert report["joint_even_if_delay_allowed"] == "infeasible"
print(report)
PY
```

## Installed simulation check

I also tested the [pre-merge wheel](https://github.com/manfromnowhere143/nisayon/tree/f200ce72754880ea78ac273645b81705455337ef)
in the separate simulation environment. Its SHA-256 was
`0d8764f203b284dde352900a147f5b60e480c7f56407ec0fafc1b59e2327d79e`.
Merging a concurrent LeRobot study changed the README. I compared the
wheels member by member. Only `METADATA` and `RECORD` changed.
The application code was byte-identical.

The [repeat script](../../../../examples/qualification/lift_threshold/installed_repeat.py)
uses the installed sender and a separate loop around the same policy
and simulator. It generated the twelve exposed trajectories again
outside the checkout. All 577 proposals, send decisions, issued
vectors, heights and simulation times matched exactly. I did not
compare internal state digests in this repeat. The recorded repeat
took 11.05 s within the script and 11.79 s including launch. It is
separate from the 488 episodes. It provides no new conditions.

The simulation environment has one metadata exception. The original
robomimic distribution requires `egl-probe` unconditionally. The
[existing macOS CPU setup](../../../../pyproject.toml) restricts that
probe to Linux. Generic `uv pip check` on this optional profile
reported the unsatisfied requirement. No GPU or EGL path was exercised.

To repeat with the combined wheel, return to its source checkout.
Use a fresh directory separate from the base install and the pinned
[external checkpoint](../../ASSETS.md). Set `W` to the absolute path
of the verified wheel and `MODEL` to the checkpoint.

```sh
O=$(mktemp -d)
UV_PROJECT_ENVIRONMENT="$O/lift" uv sync --frozen --extra simulation
P="$O/lift/bin/python"
uv pip install --python "$P" --no-deps --reinstall-package nisayon-workspace "$W"
cp examples/qualification/lift_threshold/installed_repeat.py "$O/"
cp docs/experiments/results/lift-threshold-2026-12-14/triple.nisayon.zip "$O/"
cd "$O"
"$P" -I installed_repeat.py "$MODEL" triple.nisayon.zip repeated
```

The command writes each start before execution and stores each new
trajectory before comparison. The receipt reports any difference.
Only load the pinned trusted model. Never replace it with a pickle
from an unverified source.
