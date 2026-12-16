# N127 · Can the receiver act while the observation driver is late?

16 December 2026. Exposed development only. No independent confirmation,
physical command or controller promotion. N117 remains separate.

## Why three routes?

N126 found a 20 ms edge that the driver crossed before it began the
fallback. The earlier serial outage kept that driver running. Compare
the same 29 bounded torques on a common three-process rig.

* Inline. The observation driver computes the fallback and sends it
  with the job. The receiver checks the returned identity and torque.
* Relay. The driver sends the observation with the job. The receiver
  computes the same fallback from that returned sample.
* Direct. The simulated source supplies the receiver with the same
  timestamped sample without waiting for the driver. Compute the
  fallback there. The worker still depends on the driver.

Each route computes one fallback. Direct and relay isolate access to the
sample. Relay and inline test calculation placement. The sensor source,
receiver and simulated plant share a host process. The driver and worker
are separate local processes. The direct input is logically independent
of the driver only. It shares the sensor, source process and machine.
This is a new matched rig. The historical N126 driver had no added socket.

The receiver owns the last admitted torque. Startup has an explicit
seed. For later releases use valid, fresh encoder data and the original
bounded damping law. Preserve the N125 original observer, OSQP A, one
pending dispatcher, digest feedback, warm start, 20 ms release and
deadline, 4 ms simulated delay, one-period input lag, 2 ms integration,
all tolerances, the three-refusal rule, withdrawal and inspection.

## Assignments

Run 45 separately reset simulations. Each of three sessions uses one
exposed reset from N125. Use block 2 job 325 and blocks 5 and 7 job 31.
Each session runs all five conditions on all three routes. Freeze the
order once before the first attempt. Shuffle condition order independently
per session. Rotate route order within condition across sessions so each
route occupies each position exactly once. Every affected job uses the
original absolute edge. Suppress no later start by design.

| Condition | Only imposed delay, measured from the job release |
|---|---|
| Ordinary | None |
| Worker | Withhold the worker reply until 22 ms |
| Driver near deadline | Delay driver input read until 19 ms |
| Driver beyond deadline | Delay driver input read until 22 ms |
| Shared source | Withhold the common input from both paths until 22 ms |

Record the actual read, validation, publication, seal, selection,
simulated latch and drive. A 19 ms target may overshoot. Retain it.
A 22 ms driver delay makes timely delivery through that driver impossible
by construction. The open questions are whether the alternative actually
commits, whether a simpler relocation suffices near the edge and whether
the entire task still finishes with the worker's missing update.

## Decisions fixed before measurement

1. The output port stores a complete candidate for one job under mutual
   exclusion. A guarded worker result published by the inclusive edge
   wins, then a timely backup. Never replace a sealed decision. Report
   missing, late, refused and unscheduled jobs separately. A port with
   neither candidate gives no qualified command. Count every such edge,
   even if its eventual sensor packet proves valid.
2. Preserve the original simulated service as a separate diagnostic. On
   an empty port, wait for the late fallback and continue the physics
   with that command. The first empty port permanently rules out a
   deadline-compliant service. The suffix is conditional on this wait.
   No actuator action under missing data is assumed. For each edge
   distinguish publication from the actual later latch and absence of
   another interval. No real-time physical application claim follows.
3. Require the original task verdict and a qualified command at **every**
   edge including startup and the final selection for a joint pass. Also
   report task-only completions, unresolved stops, falls, constraint
   failures, vetoes, missing starts, computation and transport times,
   post-edge latches, and every first difference between paired histories.
   At the affected release require identical prior sensor, applied,
   selected, drive and physics histories, current observation and current
   applied input for a matched mechanism claim. Keep mismatches in totals.
4. Advance direct access for another development test only if every
   acquired history verifies, all three direct driver-beyond cases
   finish with joint passes and matched timely backup wins over both
   alternatives, no paired joint or task losses occur in ordinary,
   worker and near-deadline trials, all nine shared-source edges remain
   unqualified, and both other routes demonstrably wait for the driver.
   A missed target or incomplete comparison closes this gate. Never
   change a default on this panel. Report the simpler path on ties.
   Count paired outcomes by reset within each condition. Three exposed
   resets give no population estimate. Report leave-one-reset-out ranges.

## Acquisition

Use the N126 native lock with numerical thread limits of one. Use one
Mac on battery, no intentional competitor or overlapping acquisition,
replay, build or upload. Require at least 70% host idle on the second
sample and no reported performance or thermal warning before each
start. Record all preflight observations, up to 20 checks three seconds
apart. Preserve every enrollment including interruptions and exceptions.
Stop enrollment on equipment or protocol failure. No replacement runs.
Check at least 512 MiB free before starting and before each trial.
Budget 3 MiB per compressed service and retain the raw packets. Present
host timing separately from the controlled native replay. Earlier
nine-release wiring fixtures, including a numeric type refusal, were
excluded before enrollment. They have no task evaluator.
