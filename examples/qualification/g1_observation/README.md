# What does the applied drive tell us?

The same command and three exact loss summaries can describe a fall
or a completed G1 tray task. Give the [reader](../../../src/nisayon/instrumentation/drive.py)
a measurement contract and captured readings. It returns every
compatible history and its applicable task label. It needs no simulator,
controller, assigned fault, trial number or expected answer.

## Install the source candidate

Use Python 3.12 or 3.13 and uv. Start at the root of this source revision.
The current distribution is `nisayon-workspace` 0.3.0rc5.
The original study used 0.3.0rc1. The tagged
v0.2.0 wheel predates this example. The [study](../../../docs/experiments/results/g1-observation-2026-12-14/README.md)
describes the two trusted inputs and the limits of this development set.
Check the [wheel identity and receipts](../../../docs/experiments/results/g1-observation-2026-12-14/INSTALL.md)
for the verified build.

```sh
T=$(mktemp -d)
uv build --wheel --out-dir "$T/dist"
uv export --frozen --no-dev --no-emit-project --format requirements-txt --output-file "$T/runtime.txt" > /dev/null
uv venv --python 3.12 "$T/venv"
P="$T/venv/bin/python"
uv pip sync --python "$P" --require-hashes "$T/runtime.txt"
uv pip install --python "$P" --no-deps "$T"/dist/*.whl
uv pip check --python "$P"
cd "$T"
"$P" -I -m nisayon.instrumentation.drive example inputs
```

Keep the pins separately from the evidence you hand to a reviewer.
These six fixtures use exposed simulator records and constructed clock
markers. The inconsistent record is synthetic. The installed example
writes a new folder and refuses overwrite.

## Review and export

```sh
read_drive_pin() {
  "$P" -I -c 'import json,sys; print(json.load(open("inputs/pins.json"))[sys.argv[1]])' "$1"
}
review_drive_record() {
  name=$1
  shift
  "$P" -I -m nisayon.instrumentation.drive review inputs/contract.json "inputs/$name.json" \
    --contract-sha256 "$(read_drive_pin contract)" --capture-sha256 "$(read_drive_pin "$name")" "$@"
}
review_drive_record complete
review_drive_record fall
review_drive_record ambiguous --export pair.nisayon.zip > verdict.json
cat verdict.json
review_drive_record partial
review_drive_record missing > missing.json
review_drive_record invalid || test "$?" = 1
```

| File | What to look for |
| --- | --- |
| complete | Supported. Eight ordered interior measurements, no loss summaries. |
| fall | Rejected. With the summaries, the slot 2 observation selects the fall. |
| ambiguous | Unresolved. Two opposed histories, one additional ideal measurement in slot 2. |
| partial | Unresolved. The measured magnitude falls outside both binary bands. |
| missing | Unresolved. All 256 histories remain possible. Only 19 have labels. |
| invalid | A powered reading contradicts both histories allowed by the supplied summaries. |

This offline command uses exit 0 for a completed review, including a
rejected or unresolved task. Exit 1 means invalid evidence. Exit 2
indicates an invocation or file error. Read `outcome` and `reasons`.
This command makes no deployment decision. Native software qualification
keeps its [own exit contract](../../../docs/REVIEWER.md#read-the-decision).

## Ask whether the same recorder can settle the question

An ideal synchronized measurement (`additional_exact_slots`) can differ
from what this recorder can establish (`same_clock`). Run this in the
installed example directory. It varies a **constructed** marker bound.
In a real review, keep the original contract pin and require calibration
evidence for any replacement.

```sh
"$P" -I - <<'PY'
import hashlib, json
from pathlib import Path
from nisayon.instrumentation.drive import assess

capture = Path("inputs/ambiguous.json").read_bytes()
pins = json.loads(Path("inputs/pins.json").read_bytes())
spec = json.loads(Path("inputs/contract.json").read_bytes())
for width in (999999, 1000000, 1000001):
    for marker in spec["clock"]["markers"]:
        marker["target_lower_ns"] = marker["source_ns"] - width
        marker["target_upper_ns"] = marker["source_ns"] + width
    contract = json.dumps(spec).encode()
    result = assess(contract, capture,
                    contract_sha256=hashlib.sha256(contract).hexdigest(),
                    capture_sha256=pins["ambiguous"])
    print(width, result["same_clock"])
PY
```

The first suggested timestamps are 6,665,000,000 and 6,667,000,000 ns
on the source clock, 5 and 7 ms after the nominal start. The third
case gives a common complete word `10011100`, with true for lost drive.
Further reading of those same eight positions cannot guarantee a
decision. The suggestion describes which gaps to fill from the original
hold or which readings to plan prospectively. A rerun cannot recover
that past event.

## Hand the packet to another engineer

Give the recipient `pair.nisayon.zip` and the expected SHA-256 through
a trusted channel. They can use the installed candidate and these
commands without the input directory. Here the author reads the pin
from the export receipt for a local rehearsal.

```sh
PIN=$("$P" -I -c 'import json; print(json.load(open("verdict.json"))["archive_sha256"])')
"$P" -I -m nisayon.instrumentation.drive inspect pair.nisayon.zip --sha256 "$PIN"
```

The Python API exposes the same calculation.

```python
from pathlib import Path
from nisayon.instrumentation.drive import assess, review_packet


def check(contract, capture, contract_pin, capture_pin, packet, packet_pin):
    decision = assess(
        Path(contract).read_bytes(),
        Path(capture).read_bytes(),
        contract_sha256=contract_pin,
        capture_sha256=capture_pin,
    )
    assert decision == review_packet(Path(packet), packet_pin)
    return decision
```

The packet carries the contract, captured bytes and derived report.
The reader verifies the evidence identities, enumerates histories
again and requires the entire saved report to match. It trusts the
declared calibration and the table of task labels. A trusted original
pin detects substitution. Replacing all evidence and the trusted pin
is outside that guarantee. The larger simulator archives have their
own readers and stay separate.

## Check the underlying evidence

From the source root, run

```sh
uv run --frozen python -m examples.qualification.g1_observation.compare
uv run --frozen python -m examples.qualification.g1_observation.balance
uv run --frozen python -m examples.qualification.g1_observation.extract > "$T/rebuilt.json"
cmp "$T/rebuilt.json" src/nisayon/instrumentation/drive_example.json
```

The [extractor](extract.py) checks the [historical packet](../../../docs/experiments/results/g1-latch-2026-12-14/retry.nisayon.zip),
then obtains the magnitudes and historical summaries from the ordered
actuator force. It creates nominal slot-center timestamps under the
constant-per-slot assumption. The [supplementary reader](balance.py)
computes a second signal from the dynamics terms. The [comparison](compare.py)
uses a separate line arrangement and enumerates all interior masks.
It checks exact schedules and outcomes. Compare the output with
[the retained result](../../../docs/experiments/results/g1-observation-2026-12-14/comparison.json)
apart from `elapsed_ns`.

## Intake for a real change

One eligible question would be whether replacing a drive recorder
with one that reports on a different clock preserves a specified
interruption decision. This requires an owner-approved incident and
a trusted, context-specific reference. The G1 labels cannot qualify
that recorder. Follow [owner comparison](../../../docs/OWNER_COMPARISON.md)
and the [complete-cost boundary](../../../docs/COST_TARGET.md).

1. Limit intake to four hours. Freeze the old and changed revisions,
   raw simultaneous application and reference observations, units,
   common marker captures and error bounds, dropped samples, event
   coverage between reads, resets, scope, evaluator and independently
   checked task labels. Keep the original files and separate byte pins.
   Record delivery, command and applied effort separately. If the
   binary assumption fails, leave this case unresolved.
2. Before revealing outcomes, freeze eligibility, assignments, available
   corrections, confirmation, deadlines, evaluator and full costs.
   Keep the second incident unopened under separate ownership. Give the
   same tools, agent access and time to ordinary native scripts, those
   scripts with ordinary dependency tracking and caching, the frozen
   existing Nisayon procedure and the new reader. Use a full reference
   when admissible. Record unsupported operations explicitly.
3. Run the owner's frozen baseline and retain all attempts. For the
   exposed rehearsal, `compare` above executes the conventional monitor
   and the installed example demonstrates review. The script expects
   prevalidated binary inputs on the named two-marker schedule. It
   cannot stand in for an owner's complete workflow.
4. Start the existing ledger in a fresh directory, before the measured
   work. Use the [effort instructions](../owner_effort/README.md)
   to record every operator's active time, shared preparation, setup,
   changes, failures, retries, review, confirmation, maintenance,
   acquisition and compute. Preserve the prospective arm mapping.
   Have the recipient inspect the packet against the external pin.

```sh
mkdir -p "$T/owner/activities"
uv run --frozen python examples/qualification/owner_effort/effort.py init \
  "$T/owner/ledger.json" --scope 'Initial decision and one separate reuse; maintenance horizon not yet agreed' \
  --protocol-reference docs/OWNER_COMPARISON.md
uv run --frozen python examples/qualification/owner_effort/effort.py assess "$T/owner/ledger.json"
```

A blank ledger remains unresolved. The twofold target requires
a confirmed correction, comparable decision quality and complete cost.
A logging-only study cannot establish it. The separate
[pad pilot](../pad_pilot/README.md) begins with object-relative
measurement and unchanged-pad repeatability under supervision.
