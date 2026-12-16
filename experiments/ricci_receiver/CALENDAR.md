# What changes if the computation never starts?

This is an exploratory diagnostic, separate from the decision in
[PLAN.md](PLAN.md). The first ten service outcomes, including stops,
were already visible when I chose it. No additional host measurements,
seeds, route selection or change to the gate.

Run three logical schedules from each of the same three resets. Recompute
the estimator, policy, contacts, sensor queue and physics from scratch.

1. Deliver every guarded reply by the inclusive edge.
2. Complete the worker update at the assigned opportunity and deliver
   that reply at 22 ms. The receiver chooses the backup. Allow the next
   update to start normally.
3. Omit just that worker call. Use the same backup at the same opportunity.
   The estimator, controller and optimizer have no update from that call.

Compare the first two histories against N126 at the original 2 ms step.
For the last pair require identical physical prefixes **through** the
assigned selection and the same next applied input. Report the first
change in the next solve's carried primal, estimate, selected command,
drive, physics and observation. Compare terminal checks and vetoes.
Compare the measured histories with the controlled ones only as a check
for identical trajectories. Timely delivery elsewhere is an assumption.
An exact match says nothing about whether each command was ready on time.

The controlled comparison asks whether omitting an update differs from
dropping its output. It gives no estimate of host delays or their cause.
If a measured service stops, its observed outcome stays unresolved
unless the original evaluator found a violation. A completed controlled
run cannot finish a measured one.
