# Can the next job still finish after a late command is discarded?

I made this follow-up decision after reviewing the 32 measured traces
and the fixed-clock comparison, while the six matched interruption
schedules were running. The seven measured misses all occurred on jobs
that did not request a second solve. Each proposed a command. Three
paired histories that completed on a fixed clock stopped on the host
clock. The selection gate failed. I keep fresh confirmation closed.

## The choice at an occupied release

I can discard a late output while keeping the latest pending **input**.
When the worker finishes during that slot, it can start on that sample
with a smaller remaining budget. It must meet the same absolute deadline.
No expired output can change torque or release a fixture. An input whose
entire window has elapsed is skipped. Only one pending job can survive.
The [ECRTS discussion of queue(1) and skip-next](https://drops.dagstuhl.de/storage/00lipics/lipics-vol165-ecrts2020/LIPIcs.ECRTS.2020.21/LIPIcs.ECRTS.2020.21.pdf#page=7)
is the prior scheduling comparison I used. The discard rule, guarded
continuation and fixed sample-to-actuation prediction here belong to this
simulation. I do not apply the paper's stability results to a humanoid.

For a late job released at k with service time D, write C for its finish.
The first job that can start with positive time left has release
j = floor(C/P). Its remaining budget is (j+1)P − C. At exact equality
C = jP that job has its whole period. With prior work still outstanding,
C includes any inherited wait. Equivalently the wait at the next
release is max(0, waiting time + service time − P) for a started
job. A fully occupied slot reduces waiting time by P. This bound
is about command availability. A timely job can still be rejected.

## Test all seven observed interruptions

I freeze [the measured archive](measured.nisayon.zip) at
`6fc640746db4a691944722729e61e8c6781014522de6b2af1eb28e9bbeba530d`.
For every observed late job, reacquire from reset with the same numerical
method. Supply that record's service durations as **imposed timing inputs**
through the selected miss, including any earlier misses and skips.
The old controller's inputs, task samples, applied commands and integration
state must match up to the intervention. After it, recompute the world.
No recorded future states or service demands enter the changed suffix.

1. Compare skipping with keeping one pending input. Give the pending job
   exactly its remaining budget. Run a third arm one nanosecond above
   that budget. All other jobs after the miss have an authored service
   time of half a period. This tests the sharp edge and the effect of
   losing that job on the closed loop. It cannot demonstrate host speed.
2. Run both disciplines again with **every** subsequent started job
   charged its newly measured policy time. These executions have separate
   host jitter. They show what happened on each invocation. They are
   not synchronized workload draws. No repeated run may replace a loss.

Check age at the scheduled command edge against the original 40 ms bound.
Retain the release sample, 20 ms prediction, independent bounded supervisor
and three-refusal cutoff. No free estimator reset or overlapping work.
A surviving pending command must finish on its own edge. Charge waiting
and service separately. Require the original task, parking and inspection.
Compare gains, losses, refusals and withheld work. If the added opportunity
fails to preserve a completion or introduces a regression, keep that
failure. Prefer the simpler skip rule on a tie. Even a gain on this
exposed interruption set does not qualify a controller or a deployment.

These seven interventions come from five source trials. Two pairs share
history. They do not represent independent samples or a latency distribution.
