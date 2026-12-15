# How many advance messages cover the two-reservation problem?

15 December 2026 · Separate exploratory question after the two-pattern
bound. The [measured comparison](PLAN.md) remains fixed. The early
30 ms runs were visible before posing this extension.

Instead of forecasting each release, ask how many distinguishable
messages the worker needs before 225 to choose a viable policy. This
is an advice complexity question. The sender knows the schedule.
The dispatcher learns a message once and can observe which prior
submitted jobs produced a timely result. It cannot see the true type
of a skipped job or inspect a held envelope before choosing.

Use all fifteen ways to place exactly two fast jobs among six.
Outside that window service is fast. Begin with no pending work or
active refusal streak. For this scheduling model grant feasibility
to every timely reply. Misses still count toward the original guard.
A slow job occupies the worker until more than 40 and at most 45 ms
after its release. A fast job completes by 15 ms after the later of
release and availability, including validation and return. No other
load or timing leak reveals the schedule. These bounds are assumptions.

With immediate dispatch a slow job denies the following two starts.
With one pending observation it denies the first. At the second, at
most 5 ms of budget has passed when the worker returns. A queued
fast job can finish in the remaining 15 ms, including the equality
case. A queued slow job still uses its own nominal release. Waiting
for a worker never moves a deadline. The only informative output is
whether a started job was timely, known at the next decision. The
previous action and observation determine the blocked releases.

1. Find which pairs survive with exact advance knowledge. Include
   return to ordinary service. Check all pairs even if no policy exists.
2. Synthesize causal dispatch trees, splitting possible schedules only
   after an observation. Seek the minimum number of initial messages
   that can cover all individually viable cases. Produce a constructive
   policy for each message and a lower bound from incompatible cases.
   Check the randomized worst-case bound separately from average
   coverage. A transmitter can always send the whole pair as a baseline.
3. Verify each proposed strategy with an independent clock calculation.
   Look for failure under a one-nanosecond violation of an assumed
   boundary. No worst-case host timing claim.
4. Separate the count of scheduling opportunities from end-to-end
   task completion. Test the policies against the G1 controller and
   score both operations after setdown. Fix the physical comparison
   before running it.

This question uses only known disturbance patterns. The messages are
experimental inputs, not a prediction result. A lower bound in this
model says nothing about a preemptive controller, alternative local
action, additional sensor, earlier signal or modified guard.
