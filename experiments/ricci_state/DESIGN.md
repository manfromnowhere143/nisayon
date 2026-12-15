# What survives a discarded reply?

A solver can finish, the receiver can decline its command, and the
controller can still initialize its next optimization from that solution.
The observation in the first calculation remains useful. Rewinding the
full controller would also rewind its contact and motion estimates.
N122 varies only the numerical starting point.

## State and time

Let x be the carried primal vector just before the call. Let y be the
value of the same field after ordinary controller processing. These
values can be absent. The solver updates the field only for a qualified
solution. The previous command, previous selected vector and x can
all refer to different calculations.

| Arm | Feedback | Before each call | Timely return, including veto | Late return |
| --- | --- | --- | --- | --- |
| A | Original digest | Retain x | Keep y | Keep y |
| B | Disposition | Copy x | Keep y | Keep y |
| C | Disposition | Copy x | Keep y | Restore x |
| D | Disposition | Copy x | Keep y | Clear |
| E | Original digest | Clear | Keep y until next call | Keep y until next call |

The copy completes just before the common [worker](worker.py) runs
the original [control call](../ricci_timing/worker.py). Nothing in
packet validation, filter update, estimator, hypothesis bank, contact
latching or guard reads or changes the checkpoint. The worker records
digests of the estimate and the primal field before, immediately after
the calculation and after disposition. The [solver](../ricci_brain01/ricci_brain/control.py)
constructs a fresh OSQP instance each time. Clearing sets the field to
None. The next solve skips the primal initialization, even across
unstarted opportunities. Startup torque and numerical tolerances agree
in every arm.

The local [channel](trial.py) retains the pending dispatcher. For job
t, validation under the selection lock fixes a timestamp v. The edge is
the nominal release plus 20 ms. A result with v beyond the edge misses,
even if CPU work ended earlier. A timely result with a supervisor veto
is ineligible. At the edge, the driver uses exactly that stamp and vote.
A deadline miss and a veto can coincide. The original receiver gives
the deadline priority. We preserve the independent veto reasons.

Only one exchange may occupy the socket. The job digest covers the
episode, tick, absolute release, hold flag, preceding torque, refusal
count and observation digest. The reply digest covers that key and
the exact returned message. B through D return both digests, v and
the disposition. The worker checks them against its outstanding job,
the proposal, the time of transmission and the receipt time. Invalid
or absent feedback ends the connection without a presumed rejection.
After one valid receipt the checkpoint is consumed. Subsequent work
waits for treatment, worker release and observed availability.
There is no asynchronous writer to an older checkpoint.

The disposition authorizes no claim about actuation. The driver logs
selection independently. The plant latches the previous decision a
period later and integrates ten substeps. The [audit](audit.py)
checks the issued torque, next latch, attachment state and sequence of
applied torques. Final selection implies no further latch. Native
[replay](evaluate.py) also checks per-interval simulated effort and
state, every generated observation and the full task through inspection.

## Measurement

Every arm uses identical public sensor processing, startup and common
diagnostics. A preserves its original command and digest exchange.
All arms pay for the observer and log buffering. Only B through D copy
the field and exchange dispositions. The protocol comparison against
A therefore includes the copy. Its costs are measured together and
also timestamped separately. E clears unconditionally before each call.

The [report](report.py) records nanosecond intervals on the shared
monotonic clock. They include clock reads and Python execution.

| Quantity | Interval |
| --- | --- |
| Checkpoint | Immediately before the arm-specific preparation to solver entry |
| Computation | Complete original controller call, with a separate thread CPU reading |
| Validation | Receipt through completed proposal validation under the receiver lock |
| Generation | Acknowledgement construction, after the lock |
| Feedback to worker | Send including serialization through decoded receipt |
| Feedback check | Decoded receipt through digest and disposition checks |
| Treatment | Checked receipt through state assignment and checkpoint retirement |
| Post-validation | Receiver validation through observed worker availability |
| Available age | Nominal job release through observed availability |

These intervals overlap. Post-validation includes instrumentation,
communication, checks, treatment and notification. It is the relevant
added occupancy after the result is known. Individual microsecond
measurements incorporate scheduler noise. Worker logs drain after the
loop. Wall cost includes drain and process teardown. Driver CPU covers
setup and service through connection close. Worker CPU has separate
readings before and after draining. The enrollment clock also charges
disk retention between attempts.

After startup the simulator delivers a sample acquired 4 ms before
each nominal release. Host lateness is measured against that release.
It does not change the prescribed simulator integration step. Pending
work can start only before its original edge. A started late job and
an expired start consume different resources. Both can force the
velocity-dependent fallback. Three consecutive refusals end an attempt.
The [task rule](../../src/nisayon/engine/contact_rules.py) can leave
an interruption unresolved when no decisive violation was observed.

## Alternatives and limits

The [OSQP interface](https://osqp.org/docs/interfaces/python.html#warm-start)
allows explicit primal initialization. The [solver paper](https://arxiv.org/abs/1711.08013v4)
also describes factorization caching. Reusing an entire solver would
introduce other state. [PIQP](https://arxiv.org/abs/2304.00290v2) and
[ProxQP](https://simple-robotics.github.io/publications/proxqp/) change
the algorithm. The [earlier Ricci comparison](../ricci_numerics04/README.md)
found that PIQP passed the numerical screen and lost task completions
when substituted. Here the strongest simple check is to remove the
primal initialization on every solve while keeping the optimizer.

[Comparing deadline-aware synthesis methods](https://arxiv.org/abs/2608.18850v1)
shows why execution semantics matter across control designs.
[Adaptive handling of deadline misses](https://arxiv.org/abs/2610.18361v1)
considers deciding when to discard or continue work. Those approaches
change the computation schedule or controller. N122 keeps both fixed
to isolate what a completed but rejected result leaves behind.
[Consecutive misses](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECRTS.2020.21)
motivate retaining runs as well as counts. This experiment measures
refusal sequences. It establishes no worst-case bound or stability proof.

The assignment sets eight sole friction coefficients before the first
step and verifies effective contact in the signals. No contact is
fabricated at an instant with no foot on the floor. A new transducer
stream, model, solver, filter and action queue start each trial. The
same seed supplies the exogenous sensor noise within a block. Changing
the physical trajectory changes future readings. Replay supplies the
verified dispatch calendar, never the old future measurements.

A trusted local capture process, common clock, source tree, solver,
assets and simulator are premises. Binding digests check identity against
a trusted record. They cannot authenticate the writer. This adapter
belongs to the experiment. It introduces no hardware operation or change
to the default controller, session export or N117.
