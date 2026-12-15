# Why the runs with fewer losses stopped

The two checks below were designed **after** the six paired results
were known. They use those resets again. They cannot qualify a policy.

## One loss at a time

All three schedules began block 3 with the same history through tick 299.
[Trial 09](evidence/confirmation/09.json.gz) validated that reply after
4.219 ms. With batch verification, the dispatcher learned of worker
availability after 37.973 ms. The next command passed the controller
check but the receiver finished validating it after 21.987 ms. Tick 328
later expired without a computation.

[Trials 10](evidence/confirmation/10.json.gz) and
[11](evidence/confirmation/11.json.gz) lost neither opportunity. They
generated identical histories through a stop at the end of tick 381.
In block 5, [trial 15](evidence/confirmation/15.json.gz) lost the reply
at tick 31, with validation at 23.741 ms. There was no archive
request. The two other runs completed.

The [reconstruction](sensitivity.py) isolated the two events. Rejecting
a reply preserves its computation and discards the command at selection.
Skipping a start omits that computation. All other jobs are available
at the deadline. Each run starts from reset, including the transducers.
No future observations are supplied. These are fixed decisions about
delivery, with no prediction of how long a changed computation takes.

| Block | Completed reply rejected | Start omitted | Outcome | Measured histories reproduced |
| ---: | ---: | ---: | --- | --- |
| 3 | None | None | Stop after 382 intervals | 10, 11 |
| 3 | None | 328 | Complete | New combination |
| 3 | 300 | None | Complete | New combination |
| 3 | 300 | 328 | Complete | 09 |
| 5 | None | None | Complete | 16, 17 |
| 5 | 31 | None | Stop after 350 intervals | 15 |

The [six runs](evidence/sensitivity.json) took 33.73 s to compute.
For every single change at tick *t*, the issued command first changed
at *t*. Applied command, drive and physics changed at *t* + 1. The
first different observation arrived at *t* + 2. Either loss sufficed
for completion in block 3. A loss led to a stop in block 5. Intentionally
discarding commands has no support as a general strategy.

## What the controller rejected

The last three replies of each interrupted trial arrived on time.
The [supervisor](../ricci_brain01/ricci_brain/policy.py) recorded
`infeasible`. The [whole-body controller](../ricci_brain01/ricci_brain/control.py)
independently checks the proposed vector against its original unscaled
rows, even when OSQP reports a solution.

Across those nine jobs **only the lower bound on right ankle roll
acceleration exceeded its tolerance**. Rows differ because the number
of stance constraints can change. Native replay checks the model joint
name, velocity column 17, position column 18 and the lower bound computed
using a 150 ms braking horizon. Column and row indices start at zero.

| Trials | Ticks | Row | Proposed violation divided by allowed violation, in order |
| --- | --- | ---: | --- |
| 10 and 11 | 379–381 | 98 | 1.639, 1.930, 1.678 |
| 15 | 347–349 | 92 | 2.045, 2.093, 2.992 |

For example, at tick 379 the lower bound was −0.226710 rad/s².
The candidate was −0.228349. The gap of 0.001639 exceeded the original
0.001 tolerance. The two runs with the same history produced duplicate
constraint arrays and proposals. There are six distinct cases.

### Can any vector satisfy the rows?

I retained the [matrices, bounds, tolerances, candidates and witnesses](evidence/constraints.json.gz)
from an offline reconstruction. The [checker](constraints.py) observes
the active solver at return. An initial probe targeted the base class,
missed the [contact adapter's variant](../../examples/qualification/contact_transition/native.py)
and stopped without producing a result after 6.04 s. Binding the
observer to the active solver recovered all nine jobs in 16.19 s,
including the search and checks. No profiler ran during live acquisition.

For each distinct case, [HiGHS through SciPy](https://docs.scipy.org/doc/scipy-1.13.1/reference/optimize.linprog-highs.html)
searched the original unexpanded linear rows with a constant objective
and unrestricted variable signs. A second calculation interpreted the
saved binary64 coefficients as [exact fractions](https://docs.python.org/3.12/library/fractions.html).
For every row it computed the larger of zero, the shortfall below
the lower bound and the excess above the upper bound, divided by
the original row tolerance. The largest ratio across all six witnesses
was below **0.000000006**. All six candidates exceeded one.

This is a positive witness within the existing row tolerances. It
establishes neither exact equality over real-valued physics nor the
optimality of a vector. A failed search would leave the question open.
[SoPlex](https://soplex.zib.de/doc/html/EXACT.php) provides an alternative
for exact linear solving. No witness was sent as a command or substituted
for an [OSQP solution](https://osqp.org/docs/solver/index.html).

## What deserves a test

An [earlier Ricci solver study](../ricci_numerics04/RESULTS.md) found
that dense PIQP passed the numerical comparison and lost task completions
when substituted throughout. The narrower question is whether a second
solve **only on a rejected candidate**, with the original objective,
constraints, qualification and remaining time, can save a complete
service. Start on these exposed cases. Compare with the existing
fallback and a full solver replacement. Charge both solves, revalidation
and dispatch. A new claim would need fresh resets, routine trials and
disturbances, including cases where the existing fallback succeeds.
