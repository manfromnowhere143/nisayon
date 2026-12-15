# Does an opportunity to recover survive actual messaging?

15 December 2026 · Exposed development study fixed before the first timed run

The [previous comparison](../ricci_research/OCCUPANCY.md) used assigned
service times. The [earlier receiver](../../examples/qualification/actuator_receipt/run.py)
measured real round trips and translated duration to occupied releases.
Here a separate policy worker runs concurrently with integration and a
receiver. Time keeps advancing during a late job. A skipped update gets
no new observation. Measure every release against an absolute schedule,
including those outside the intervention. No robot connection.

## Freeze the comparison

Use the same exposed reset (150 g, seed 11), candidate arm, OSQP,
20 ms period and inclusive deadline, startup torque, one-interval
command delay, ten substeps and sensor pipeline as Ricci Brain 01.
Recompute from reset on every attempt. Keep the original thresholds
through 650, then withdraw and approach inspection through 800 under
the existing [service rule](../../src/nisayon/engine/contact_rules.py).
Keep the same plant, estimator, solver memory, actuator queue and
sensor history. The service target is unchanged through 650.

Run the following six assignments in order and again in reverse.
Each begins with a fresh worker. Only started jobs in 225–230 outside
the listed reservations receive a deliberate wait to at least 30 ms
after their nominal release. A reservation removes the wait. It does
not manufacture a timely result. Keep measured overshoot.

| Case | Reserved calls | Hold until 30 ms |
| --- | --- | --- |
| Ordinary | All | None |
| A | 225, 228 | Before sending the result |
| B | 226, 228 | Before sending the result |
| C | 226, 228 | After receiving the acknowledgment |
| D | 227, 228 | Before sending the result |
| E | 227, 230 | Before sending the result |

First check fixed service and exact reproducibility against the earlier
one-worker motion through 650 or termination. Include the new after-ack
control. If the motion check fails, keep the failure and diagnose it
before claiming comparability. In B, 225 should miss, 226 should be
unavailable, and 227 should miss, exhausting the guard before 228.
In C, the same blocked worker can leave a usable proposal at the receiver.
Whether the task and service positions survive requires integration.
A, D and E were the three prior successes. The small panel is deliberate.
It estimates neither reliability nor the best pair.

## Keep the clocks separate

The main process owns the simulated plant and a local bounded backup
computed from the latest velocity and last accepted torque. The receiver
checks the worker response against the issued observation, epoch, tick,
limits and release flags. Record completion of those checks separately
from receipt of the acknowledgment by the worker and the receiver's
observation of worker availability. Only a checked result at or before
the edge can be selected. Require observed availability by the nominal
release to dispatch again. No waiting input queue. Preserve a late job's
worker memory, discard its output and feed the actual admission state
back to the next job. Three consecutive refusals end the experiment.
A stop is no evidence of safe recovery.

Record wakeup, scheduled and actual latch, backup, dispatch, policy wall
and thread CPU, validation, acknowledgment, ready and integration times.
Individual waits use the shared monotonic clock on this host. Simulated
sensor time is a separate clock. Count late backups and plant overruns.
Keep measured lateness visible even when the trajectory finishes.
A software write cannot establish device application or a hard bound.

Reconstruct admission and availability from the records. Recompute
the task, verify the actual command sequence, and run the policy and
simulator again under the observed decisions. Compare all states,
sensor inputs, command history and simulated drive hashes. Report
losses and gains against the fixed control separately. Keep interrupted
attempts. No policy selection, fresh confirmation or physical operation.
