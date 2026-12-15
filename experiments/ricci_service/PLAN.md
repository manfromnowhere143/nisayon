# N126 | Can the receiver use the proposed command or its fallback?

15 December 2026 · Exposed development only · G1 tray simulation

## Question and fixed controls

The original A controller interrupted three times during N125. A replay
can validate the recorded schedule. It cannot resolve whether another
run would suffer the same interruptions.

Repeat only N124 block 2 (seed 4265574752, 150 g tray, friction 0.60)
on the same Mac with the N125 original observer. Keep the pinned OSQP
worker, warm start, digest acknowledgement, one pending dispatcher,
20 ms receiver edge, 4 ms simulated sensing delay and one-period input
delay. Preserve all controller and evaluator tolerances, including the
three-refusal stop and all checks through withdrawal and inspection.
No archive job, forced entry delay or target correction. Do not actuate
the shadow rule. No hardware or new seed.

## Eight services in four separately started sessions

Freeze the full order and sources before starting. Use fresh processes
and resets, with no simultaneous trials. The first two sessions each
run a sham and a hold. In the hold, keep job 325's completed reply
until at least 22 ms after its release. Use the existing delay check
on both paths. Flip a coin for the first order and reverse it in the
second session. Measure inline fallback computation in all four.

The other two sessions are a separate overhead comparison. Use the
sham twice in each. Enable the two extra monotonic clock reads around
the fallback and append their pair on one run. The other run uses the
unmodified fallback. Randomize first order and reverse it. Keep the
same worker instrumentation. Never substitute these runs for an
interruption in the primary four.

Use the existing Python 3.12 native lock, single-thread numerical
settings, macOS arm64 host, battery power and no intentional competing
load. Do not run a replay, build or bulk transfer in a measurement
window. Before each service require at least 70% aggregate host idle
over the second top sample, the same power source and no reported
thermal or performance warning. Record all preflight samples and the
post-run sample. Retry preflight only, up to 20 samples with three
seconds between. Retain every attempt after enrollment. Record absent
thermal telemetry as unavailable. There is no host isolation guarantee.
Check at least 192 MiB free before enrollment. Earlier packets and
this bounded eight-service output are expected to use under 64 MiB of
additional storage. Preserve incomplete runs and exceptions.

## Decisions

First reconstruct the 91 historical services and the 11 A records
from N124 and N125 in particular. Retain the earliest differences,
including any mismatch. Historical input channel status is unknown
from sensor digests alone. Derive it only after validating the native
sample history. Never infer application from a selected command at
the end of a trial.

For the four measured diagnostic services require verified records,
native reconstruction, both actual job-325 losses under the hold,
timely admitted controls at that job, matching physical prefixes
within each pair, the declared host profile and all four completions.
Otherwise keep the gate closed, localize divergences and preserve
unresolved outcomes. Report fallback availability separately for
every selected fallback after startup. Unknown or late mandatory
backups preclude a positive readiness claim. At startup the existing
seed torque is explicit. There is no first packet.

Compare overhead within each of the two separate pairs. Report the
change in preparation duration, validation age, availability, misses
and service outcomes. Show tails as well as medians. Retain clock
bounds for uninstrumented runs. No cost equality test, extrapolation
from individual ticks, worst-case guarantee or promotion. A pass
permits more development only. Do not reopen N125 confirmation or
the N117 reserve.
