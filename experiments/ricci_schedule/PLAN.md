# Can earlier selection save the next command?

16 December 2026 · N128 · locked development comparison on disclosed
G1 tray resets. No fresh enrollment, hardware, registration or controller
promotion. Keep N117 separate.

At release 489 of [N127](../ricci_receiver/README.md) trial 7 both
commands were present by 5.627 ms. Integration finished at 7.493875 ms.
The receiver closed at 42.060750 ms. Of the gap, 12.506125 ms was
scheduled. A return at 20.010000 ms followed by a long delay and a
return at 42.050750 ms followed by 10 µs both fit the record. The
question is where excess occurs on **new** executions and whether a
simpler wait preserves the next fresh sample and command.

## Invariants and controls

Run the N127 measurement in a new process per attempt. Preserve OSQP A,
the original observer and guard, digest feedback, numerical memory,
one pending dispatcher, sensor checks and draws, bounded damping and
last admitted torque. Preserve 20 ms absolute deadlines, 4 ms simulated
sensor delay, one-period input lag, 2 ms physics, tolerances, three
consecutive refusals and full withdrawal and inspection. Never credit
a late candidate. A diagnostic wait permanently excludes a joint pass.
Use the direct route on both sides except in the paired relay control.

The [order](protocol.py) fixes 40 attempts. Each row below describes
pairs. Within a phase reverse the order on alternate pairs. Reverse
the first pair between the first two phases, and between the first
and last. One host, no build, replay, upload or concurrent acquisition.
Retain every start, stop and missed exposure. No replacements.

1. Eight attempts compare the unchanged N127 loop with the same staged
   wait under observation. Use ordinary block 7 at 489, ordinary block
   2 at 197 and the original worker holds until at least 22 ms at 31
   in blocks 5 and 7. These four pairs start without an imposed wait
   on the ordinary controls. Review the actual trace before phase two.
2. Twenty observed attempts compare staged against one preliminary
   sleep. The absolute deadline and final select loop are identical.
   Change only the edge wait. The release wait stays staged. Earlier
   [single waits](../ricci_timing/README.md) had large overshoot.
   One preliminary sleep retains a shorter final interval while
   removing one opportunity to block. The first four pairs repeat
   the phase-one cases. Add the six challenges below. No parameter
   search. Report failure to witness a spontaneous crossing separately
   from deliberate faults.
3. Four attempts address a different dependency. On blocks 2 at 325
   and 7 at 31, keep the staged receiver and compare a common input
   withheld until 22 ms with the same fresh input released no earlier
   than 15 ms. Use the same source thread and require actual delivery
   before credit. This changes an upstream availability requirement.
   It cannot establish a scheduler benefit or that a device can meet
   that requirement.
4. Eight lower-overhead attempts run the four original pairs with
   the probes removed on both sides. Compare unmodified N127 with
   one preliminary sleep at closure only. Run regardless of whether
   observing the original changed the command history.

The six additional pairs in phase two are as follows.

| Case | Reset, job | Common intervention on both arms |
|---|---|---|
| Wait | 7, 489 | Hold the main thread at the return boundary until at least 42 ms |
| Before | 2, 197 | Hold plant progress until 42 ms before drawing the next required sample |
| After | 5, 724 | Hold plant progress until 42 ms immediately after queuing that sample |
| Driver | 2, 325 | Driver read at or after 22 ms with direct input |
| Relay | 2, 325 | Same driver read constraint with returned input |
| Source | 2, 325 | Common input withheld until 22 ms |

A 42 ms hold is designed to cross the next 40 ms deadline. Measure
the actual start, return and next release. If the start is already
past the target or the following interval is absent, the exposure is
missed. These forced cases test the causal ordering. They cannot earn
an architecture change. A skipped worker delay is a missed exposure.

## Timing and validity

The [trace](design.py) brackets each sleep, the final wait if entered,
return, lock request and acquisition, publication, seal, release, input
retrieval and integration. Mark capture at substep 8 before and after
the sensor call and after the queue append. Preserve process and
native thread identity. A sample in a simulator queue cannot be used
until valid delivery. Keep the actual later latch and final absence.
The reference is unchanged, so probe-only fields there remain unknown.

The three bounded buffers each have 30,400 positions. On overflow
count dropped events and invalidate that comparison. Use a monotonic
bracket around continuous time and thread CPU. Report bracket widths
and flag localized intervals with either endpoint wider than 50 µs.
Only bracketed, unambiguous times may support a crossing claim.
Intervals are descriptive. No inference of runnable or blocked state
from these clocks alone. The host has command-line developer tools and
no available System Trace recorder. Preserve coarse power events and
compare continuous time against the monotonic bracket. An offset
change outside ±1 ms, a power transition overlapping the run, a
changed supply or a warning excludes positive inference. Retain the
run. Ambiguous power overlap counts as interference.

Preflight requires AC power, no reported performance or thermal warning
and at least 70 percent idle on the second sample. Allow 45 checks
three seconds apart before closing enrollment on a failed preflight.
Check at least 1 GiB free initially and per start. Reserve 6 MiB per
compressed service within that allowance. Stop on a process, storage,
contract, source, replay or identity failure. Limit each child to
90 seconds and each phase to 1,600 seconds of runner time. Underlying
waits, command transport and process startup remain charged. Six
nine-release wiring fixtures exercised the hooks without task scoring
before enrollment. They are outside the comparison.

## Decision

Use the [frozen evaluator](rules.py). Count by service with all assigned
pairs in the denominator, including unresolved outcomes. Report
reach, matched prefixes, command coverage, first and subsequent misses,
vetoes, actual costs and complete inspection. Require matching through
the assigned observation and applied input, including earlier issued
commands, physics and drives. Retain the first difference of each type.
Compare nearest-rank tails within trial. These dependent opportunities
and exposed resets supply no binomial reliability estimate.

A development candidate requires all observer, scheduling and light
pairs valid, reached and matched. Require at least one paired gain on
completion with every deadline met in an ordinary or worker case,
repeated on that same reset and condition without probes. No paired
task or joint loss is allowed in either scheduling comparison. Reject
a stale shared-source command. For both comparisons cap the median
paired ratio separately at 1.10 for process CPU per release, elapsed
time per release and summed process high-water memory estimates.
Memory is the parent peak plus the child high-water statistic, not
simultaneous residency. Report absolute costs and communication too.
Trace disagreements are unresolved unless the lighter comparison
supports the same decision. For any proposed rescue, regenerate both
schedules at 2, 1, 0.5 and 0.25 ms before interpreting it. A reversal
precludes a robust claim. Retain the original N127 numerical control.

A separately scheduled receiver requires a **spontaneous**, matched,
first loss on the same ordinary release under both waits. Require a
qualified worker, integration and the needed queued sample by the
first edge, an unambiguous wait return past the next edge and a valid
path to release the fresh sample in time. Only then test a separate
schedule against both simpler controls with synchronization, communication
and CPU cost. No conditional launch on a synthetic hold alone. A tie,
missing window or failed gate leaves the staged reference and controller
unchanged.
