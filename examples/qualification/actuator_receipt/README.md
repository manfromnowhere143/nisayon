# Did the receiver validate the command in time?

A policy can return within its budget and miss the deadline at the
next process. A late reply can also acknowledge a timely receipt.
[The G1 study](../../../docs/experiments/results/actuator-receipt-2026-12-14/README.md)
checks which distinction changed the tray task.

## Review the evidence

Use the current repository with uv and Python 3.12. These additions
postdate the tagged 0.2.0 package. The base environment can review
the experiment without the native solver or simulator.

```sh
uv run --frozen python -m examples.qualification.actuator_receipt.review
uv run --frozen python -m examples.qualification.actuator_receipt.comparison
```

The first command checks 28 trajectories. Add `--full` for the
measurements, numerical retries, state hashes and timing exceptions.
In `natural` expect eight supported task outcomes, three late validations
and three occupied releases. In `boundary` the edge completes and the
next nanosecond does not. The second command compares the installed pair
and counts ambiguous validations using zero, one and two prior exchanges.

The [reviewer](review.py) binds five external pins. The [comparison](comparison.py)
binds the additional installed archive. Keep these pins separately from
an acquisition you intend to review. A zero exit confirms that the
review ran. Invalid evidence exits 1. Invocation and file errors exit 2.
Read the task, timing and confirmation fields separately.

## Check a serial exchange

```python
from hashlib import sha256
from nisayon.engine.actuator_receipt import Exchange, Receipt, review_receipts

key = sha256(b"example command").hexdigest()
receipt = Receipt("boot-a", 7, key, 19_000_000)
job = Exchange("boot-a", 7, key, 0, 5_000_000, 23_000_000, receipt)
assert review_receipts([job], 20_000_000)[0].status == "unresolved"
assert review_receipts([job], 20_000_000, shared_clock=True)[0].status == "within"
```

These are illustrative timestamps. Supply one ordered epoch of sender
release, dispatch and checked reply times, each matched to a receiver
validation stamp by epoch, release number and command SHA-256. Numbered
gaps are allowed for skipped jobs. The enclosing manifest checks complete
enrollment. Use a new epoch for each reset. Supply `shared_clock=True`
only with a verified common origin and rate. For a justified relative rate
bound use `max_drift_ppb` instead. The [math and assumptions](../../../docs/experiments/results/actuator-receipt-2026-12-14/CLOCKS.md)
explain what happens with missing evidence, contradictory clocks or an
uncertain deadline. The API provides offline evidence and no hardware commands.

## Execute a local pair

Run from the repository root on a POSIX host with support for passing
a socket descriptor to a child process. The [locked environment](../../../experiments/ricci_numerics04/native/uv.lock)
uses MuJoCo, OSQP and PIQP. First use may fetch the [pinned model assets](../../../experiments/ricci_brain01/reference.json).
The [Unitree G1 license](../../../experiments/ricci_brain01/UNITREE_G1_LICENSE.txt)
applies to those assets. No robot connection is used.

```sh
(cd experiments/ricci_numerics04/native && uv sync --frozen --no-dev --python 3.12)
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$PWD:$PWD/src:$PWD/experiments/ricci_brain01"
PY="$PWD/experiments/ricci_numerics04/native/.venv/bin/python"
LAB=examples.qualification.actuator_receipt
OUT="$(mktemp -d)"
"$PY" -m "$LAB.run" smoke "$OUT/smoke"
"$PY" -m "$LAB.export" "$OUT/smoke" "$OUT/smoke.nisayon.zip" > "$OUT/receipt.json"
PIN="$("$PY" -c 'import json,sys;print(json.load(open(sys.argv[1]))["sha256"])' "$OUT/receipt.json")"
uv run --frozen python -m "$LAB.review" --archive "$OUT/smoke.nisayon.zip" --sha256 "$PIN"
```

The native writer will only create a new folder. A failed or interrupted
attempt keeps its start. Investigate that folder before a separate
attempt. Incomplete acquisition does not export as a complete comparison.
Host timing can change the outcome. A fresh archive has its own pin.

## Execute the wider comparison

Use the variables above. The ordinary frame measures every job. The stall
frame charges measured service at the two exposed retries and uses fixed
timing elsewhere. All actual timings remain in the record.

```sh
"$PY" -m "$LAB.run" natural "$OUT/natural"
"$PY" -m "$LAB.run" stall "$OUT/stall"
"$PY" -m "$LAB.workload" "$OUT/workload"
"$PY" -m "$LAB.workload" "$OUT/boundary" --phase boundary
for FRAME in natural stall workload boundary
do
  "$PY" -m "$LAB.export" "$OUT/$FRAME" "$OUT/$FRAME.nisayon.zip"
done
```

Use the emitted SHA-256 for each separate review. The workload and
boundary commands always use the published smoke and stall timings
under their original pins. They regenerate motion and observations
from reset. They never silently substitute a new local run. Reviewing
these two frames requires their parent archives. See the [workload contract](../../../docs/experiments/results/actuator-receipt-2026-12-14/WORKLOAD.md).

The [sender](run.py) and [local receiver](receiver.py) use an inherited
socket pair. The receiving process computes a backup and validates a
bounded proposal. It does not recompute the controller's optimization.
The [audit](audit.py) independently checks matching bytes, timing and
the original G1 predicates. The [schedule reader](schedule_review.py)
checks the charged histories without importing the producer.

## Block a proposal

Use the [native setup above](#execute-a-local-pair). The outage test
also requires the pinned smoke, stall and workload archives. Use a new
output directory for each acquisition.

```sh
"$PY" -m "$LAB.outage" "$OUT/outage"
"$PY" -m "$LAB.export" "$OUT/outage" "$OUT/outage.nisayon.zip" > "$OUT/outage.json"
PIN="$("$PY" -c 'import json,sys;print(json.load(open(sys.argv[1]))["sha256"])' "$OUT/outage.json")"
uv run --frozen python -m "$LAB.review" --archive "$OUT/outage.nisayon.zip" --sha256 "$PIN"
```

For the [retained comparison](../../../docs/experiments/results/actuator-receipt-2026-12-14/OUTAGE.md)
use the base environment alone.

```sh
uv run --frozen python -m examples.qualification.actuator_receipt.review --outage
```

Read the source run first and the installed repeat second. In
`missed_edges`, `serial` and `separate` concern preparation in the
receiving process. The corresponding `_seen` entries require a reply
back at the caller. The inline computation runs on the sensor input.
All three use fixed deadlines. The 180 g trajectory finishes unresolved.
Every run remains development evidence. Live host measurements can vary.
The [probe](outage.py) needs POSIX sockets, child processes and the
Python thread CPU clock. It has no hardware output.
