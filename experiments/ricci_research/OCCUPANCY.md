# Can both selected calls actually start?

15 December 2026 · Exploratory comparison fixed after the
[admission result](RECOVERY.md), before running the occupied worker.

Keep the same G1 reset, 20 ms inclusive edge, 30 ms outage at 225–230,
one-interval application delay and original task. Repeat every assignment
of zero, one and two reserved releases, plus the all-timely control.
A reservation shortens service to 20 ms only if a job starts. A skipped
reservation cannot move. Count allocations, jobs, refusals, realized
timely calls and setdowns separately. Keep all outcomes.

Use the [one-worker clock](../../src/nisayon/engine/command_delivery.py)
from the [earlier comparison](../../docs/experiments/results/command-delivery-2026-12-14/README.md).
This isolates the difference from the every-release clock. As before,
a late job retains its computed worker state but cannot issue its proposal.
At a busy release, skip the entire worker update. Only the local guard
can use the new observation for bounded continuation. Keep the simulated
plant, sensor stream and scheduled torque moving. Service includes all
worker occupancy through validation. There is no waiting queue, additional
reply delay, preemption, substitute worker or measured latency here.
A real receiver can have [different timing](../../docs/experiments/results/actuator-receipt-2026-12-14/README.md).
Keep the every-release case as a comparator and a full reset as fallback.

A 30 ms job consumes its own command opportunity and blocks the next.
Assuming no other veto, a pair can avoid three consecutive refusals
only if it starts both jobs and separates the two blocks of refusals.
The possible pairs are (225, 228), (227, 228) and (227, 230). This
prediction concerns eligibility. Check task completion in closed loop,
including any skip at 231. Reconstruct the clock independently using
absolute finish times. Check the all-timely motion and outcome against
the earlier nominal control. Compare each assignment to the earlier
history, including both directions of a change in task completion.
Repeat the first success and first lost completion in lexicographic
order from reset, if present. Record total and repeated execution time.
A repeated reset does not change the exposed status of this experiment.
