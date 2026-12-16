# Ricci Brain research API

The simulated robot is holding a tray when six commands in a row
arrive late. Suppose only two can arrive on time. Which two would
let it finish?

On one exposed G1 reset, **6 of 15 pairs finished when every job
could start. Only 3 of 15 finished with a single busy worker.**
Reserving calls 225 and 228 led to setdown in both models.
Reserving 226 and 228 worked in the first model. In the second,
the worker was still busy at 226 and the supervisor ended the run
before 228. Neither model expedites a physical command.

The [N128 reader](../ricci_schedule/REPRODUCE.md) follows one more
step. Inspect a wait, the port lock, the simulated sensor queue and
the next command on one host clock. Unobserved probes stay absent.

The [N127 receiver experiment](../ricci_receiver/README.md) follows
a single velocity sample along three paths. Its [read-only interface](../ricci_receiver/reader.py)
shows whether the receiver had a command at 20 ms, what the simulator
eventually used and when it latched that input.

For measured services, the [N126 reader](../ricci_service/README.md#inspect-an-interval)
follows both candidates through withdrawal and inspection. It checks
a complete 800-interval history or an interrupted prefix from the
source checkout. It leaves this session and fork API unchanged.

The [measured follow-up](../ricci_timing/README.md) runs the worker
in a separate process. On the same reservations a delayed reply stopped
both attempts. Delaying worker availability after acknowledgment let
both finish, including withdrawal and inspection. These are local
software timings with a simulated plant.

I later [delayed one reply on each of two resets](../ricci_recovery/FOLLOWUP.md)
to reproduce two falls with an experimental solver. A [2 mm change to
the landing target](../ricci_warning/README.md) let the robot finish
both services. Asking earlier had no effect until the foot landed.
The comparison with the retained controller remains open.

The [contact study](CONTACTS.md) found that a fixed 60 mm finger with
15 mm of repositioning covered both jobs. Under split feedback a return
jaw completed 16 of 16 assignments, a contact-coordinated pair 8 of 16,
and a pair with an ideal 3000 N/m link 16 of 16. A conservative wait
tied the corresponding contact totals. The 2,160 rows comprise 1,728
finger and 432 palm assignments with repeated numerical checks. They
start at the fixture and leave mobility and final hand design open.

[Use the API](#call-the-controller) · [Compare the futures](#change-a-decision)
· [Worker availability](#can-the-worker-start) · [Timing records](evidence/recovery.json) · [Contact experiments](CONTACTS.md)
· [Methods and prior work](DESIGN.md)

## Reproduce from source

Start in a fresh checkout with Python 3.12 and uv. This research API
uses the [Brain 01 lock](../ricci_brain01/uv.lock) and the source tree.
It adds no dependency to the installed Nisayon package.

```sh
(cd experiments/ricci_brain01 && uv sync --frozen --python 3.12)
export PYTHONPATH="$PWD/src:$PWD/experiments/ricci_brain01"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
P="$PWD/experiments/ricci_brain01/.venv/bin/python"
"$P" -m experiments.ricci_research review
```

This checks the [index](evidence/index.json), compares the retained
histories, checks the schedule assignments and recomputes the finite
contact tables. Use `--full` to include those tables. The index digest
is `c3b3200fee473182350836030fc4d2878d45ddd428ff30417692a51a3958fc44`.
Keep the checked source revision or an independent pin. A new digest
supplied by the same writer cannot authenticate an experiment.

To run native code, acquire the externally licensed [reference files](../ricci_brain01/reference.json)
once. The [fetcher](../ricci_brain01/ricci_brain/model.py) checks them
against the manifest. See the [Unitree notice](../ricci_brain01/UNITREE_G1_LICENSE.txt).
Use a new destination. The original raw models stay local.

```sh
"$P" -c 'from ricci_brain.model import fetch_reference; fetch_reference()'
"$P" -m experiments.ricci_research review --resume --contacts
"$P" -m experiments.ricci_research run "$(mktemp -d)/study"
"$P" -m experiments.ricci_research.occupancy "$(mktemp -d)/occupied"
"$P" -m pytest --import-mode=importlib -o addopts='' -q \
  experiments/ricci_research experiments/ricci_brain01/tests experiments/ricci_brain02/tests
```

The second command reconstructs the three controller histories and
simulates 1,728 supported finger assignments and 432 palm assignments.
The third generates three G1 episodes, compares the controller and
physics, runs the restart study and searches the timing interventions.
Read `g1/g1.json`, `branches/branches.json` and `recovery/recovery.json`
in the destination. The fourth command tests a single occupied worker
and writes `occupancy.json`. A completed comparison can contain a fall or an
unresolved outcome. The original platform was macOS arm64 with Python
3.12.13, MuJoCo 3.3.2, NumPy 1.26.4, SciPy 1.13.1 and OSQP 1.0.4.
Exact replay can refuse other runtimes. Do not loosen equality to pass.

## Call the controller

A [Session](session.py) owns one instance of the unchanged
[policy](../ricci_brain01/ricci_brain/policy.py). A reset fixes the
task, arm, reference model, source identities, runtime, actuator order,
initial memory, clock and startup torque. Use a unique reset ID for
each acquisition. IDs alone cannot establish independent resets.

```python
from experiments.ricci_research import Release, Reset, Session
from experiments.ricci_research.review import load
from nisayon.engine.io import decode_json
from ricci_brain.interfaces import observation_from_dict

# A pinned two-frame example. Replace these packets only in a new experiment.
frames = decode_json(load()["nominal.inputs.json.gz"])["frames"]
brain = Session(Reset("nominal"))
for frame in frames[:2]:
    obs = frame["observation"]
    if obs is not None:
        obs = observation_from_dict(obs)
    decision = brain.step(Release(frame["previous_sha256"], frame["tick"], obs))
    print(decision["action"], decision["guard"], decision["state"]["phase_s"])

prefix, pin = brain.export(), brain.pin
again = Session.resume(prefix, expected_pin=pin)
assert again.state() == brain.state()
```

An external caller supplies a [typed Observation](../ricci_brain01/ricci_brain/interfaces.py)
using the episode clock and original sensor frames. Use the header's
actuator order for the 29 joint positions in rad and velocities in rad/s.
The gyro and specific force use the body IMU frame. Each left/right
wrench is force followed by moment in N and N m at its local ankle
or wrist site. The validity flags cover IMU, encoders, feet and wrists.
`None` is an explicit missing observation. Never synthesize a zero sensor.
Tick 0 has no delivered packet in the native study.

The release tick counts 20 ms intervals. The packet tick counts sensor
captures. Supply the current prefix pin with each release. Duplicate or
regressing packets, future delivery outside the original 0.1 ns tolerance,
malformed values, wrong resets and gaps in the release sequence are refused
before the policy runs. The existing supervisor handles valid but stale
packets and channel loss. A native exception ends the session. Resume only
from a verified prefix. This API assumes a single local writer.

Inspect the proposal presented to the guard, the guarded issue, the
command scheduled for this interval, belief, solver diagnostics, and
memory separately. The guard sees a supplied elapsed duration in integer
nanoseconds. The edge is inclusive. The proposal can be a held or
infeasible vector. `measured_drive` stays absent in a policy-only call.
The world hashes actual simulated actuator force across all ten substeps.
A change to a discarded proposal can still change future memory.

## Change a decision

[World](world.py) keeps the simulator, measurement, task truth, random
generator and observation queue outside the policy. Take a boundary
immediately before release 225. The two continuations below share every
earlier input and recompute all later contacts, observations and actions.

```python
from hashlib import sha256
from experiments.ricci_research import World

parent = World("deadline").advance(225)
recipe = parent.checkpoint()
pin = sha256(recipe).hexdigest()  # retain independently before transfer
restored = World.restore(recipe, expected_sha256=pin)
for slots in ({225, 226}, {225, 228}):
    run = restored.fork()
    while not run.ended:
        run.step(validation_ns=20_000_000 if run.tick in slots else None)
    print(sorted(slots), run.tick, run.outcome()["execution_end"], run.outcome()["completed"])
assert parent.checkpoint() == restored.checkpoint()
```

The two jobs reached 230 and 650 intervals respectively. The cheap
alternative to search here is the existing guard itself. It stops after
three consecutive refusals. Splitting six late calls with one timely
call still leaves a run of at least three. Of the 15 pairs, just six avoid
this forced stop. All six actually finished on this reset. That last
fact required executing the trajectories. The guard alone cannot
promise progress, contact or setdown.

## What was checked

| Reference | Releases | End | First changed release | Different drive | Different observation |
| --- | ---: | --- | ---: | ---: | ---: |
| Nominal landing | 650 | Setdown | 300 | 301 | 302 |
| Same nominal run, later cut | 650 | Setdown | 500 | 501 | 502 |
| Compound change | 253 | Fall | 235 | 236 | 237 |
| Deadline interruption | 228 | Censored | 227 | No shared later interval | No shared later packet |

The first three changes impose a one-nanosecond overrun. Each retained
the original outcome category. Making only 227 timely extended the
interrupted run to 231 releases before another stop. The three distinct
references together contain 1,131 releases counting the nominal history
once. The separate recorded-command replay found zero maximum state
error in each. The session-driven plant matched every original integration
state at control boundaries. The [16 continuations](evidence/branches.json)
matched their respective full executions, including the adverse outcomes.

The 16 comparisons combine four cuts, two reconstruction methods
and two treatments per cut. They test agreement across histories.

The [recovery search](RECOVERY.md) evaluated all 22 schedules with up
to two restored slots, then the all-timely control and two fresh reset
repeats. The original run took 43.07 s in total, including 2.49 s for
the parent and 23.76 s for search. Copying a live parent took 66–130 ms
in the [restart comparison](BRANCH.md). Rebuilding from an 868 or
869 byte recipe took 2.11–4.46 s. Neither belongs in the 20 ms loop.

**Scope.** The first comparison changes eligibility while allowing
computation to start at each release. A real busy worker may skip the
next release. The [command study](../../docs/experiments/results/command-delivery-2026-12-14/README.md)
and [receiver study](../../docs/experiments/results/actuator-receipt-2026-12-14/README.md)
show why dispatch, validation and applied effort need separate evidence.
The result is conditional on one exposed simulation, a prescribed grasp
and this timing intervention. There is no new deployment, general controller
improvement, physical dexterity or independent confirmation.

## Can the worker start?

A reservation at a particular release makes its job take 20 ms instead
of 30 ms. When an earlier job is still running, that reservation goes
unused. In the [second comparison](OCCUPANCY.md) the guard always runs.
A late job keeps the new estimator and solver state. A skipped job gets
neither. The [adapter](occupancy.py) takes over a disposable simulation
at release 225. Only the original reset and the prefix can use the
standard session restart contract.

| Reserved releases | Every job starts, setdown time | One worker, setdown time |
| --- | ---: | ---: |
| 225, 228 | 11.48 s | 11.70 s |
| 226, 228 | 11.72 s | Stopped after 228 intervals |
| 226, 229 | 11.72 s | Stopped after 228 intervals |
| 227, 228 | 11.46 s | 11.74 s |
| 227, 229 | 11.72 s | Stopped after 231 intervals |
| 227, 230 | 11.74 s | 11.46 s |

All other pairs and all seven assignments with fewer reservations
stopped in both models. No pair gained a completion. The fastest
observed pair changed. These are task times on the simulated clock.
The three possible pairs predicted by the timing calculation all
finished here. The calculation alone could only rule pairs out.

The [reader](worker_review.py) checks the [second record](evidence/occupancy.json.gz)
against an absolute clock, the last sensor used by the worker, refusal
counts, the original comparison and the all-timely motion. Run
`review --full` to inspect actual job counts after the common prefix.
The archive SHA-256 is
`4a3316e51af3203edd4683e44c9aa24d1f9cc4437106cc6ace4ca15a35bf5740`.
The second study took 26.16 s of host time, including 2.57 s of setup,
16.11 s of search and control, and two repeats from reset. A separate
process reproduced the 23 assignments and both repeats, apart from host
timings. A later veto still occurred on each successful pair, after
the six-call window. A timely worker alone cannot guarantee admission.

## Verification on 15 December 2026

A fresh process reproduced all three controller histories, the branch
comparisons, all 22 timing assignments and the all-timely control.
Native contact replay reproduced every retained row. The Ricci suites
above passed 150 tests. Use importlib mode when testing the two older
suites together because both contain a module named `test_evidence`.

In the repository's separate base environment the following 247
tests passed. They cover evidence handling, the engineering register,
contact recording, command delivery and actuator receipts.

```sh
PYTHONPATH=src .venv/bin/python -m pytest -o addopts='' -q \
  tests/test_predictive_sufficiency.py tests/instrumentation/test_engineering_register.py \
  tests/engine/test_{drive_observation,actuator_receipt,evidence_io,actuation}.py \
  tests/engine/test_{command_delivery,contact_reference,contact_transition,contact_packet}.py
```
