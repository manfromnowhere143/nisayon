# What did one missing reply change?

N124 · Exploratory checks after the measured comparison

## Two falls

Full PIQP fell twice in the live panel. Each run lost exactly one
reply. On block 2 the receiver was late at tick 325. On block 5 the
experiment had deliberately held the reply at 31. Both runs had a
qualified primary on every dispatched QP.

I returned to each reset and [ran each controller twice](falls.py).
Every job started. One branch delivered every reply by the deadline.
The other set validation of just that one reply to 22 ms. The policy
still computed it, acknowledged it and kept the qualified primal.
Each pair had identical preceding motion and the same observation
at the change. Nothing supplied the later sensor stream.

| Block | First changed issue | First changed drive and physics | First changed sensor | D with timely reply | D with loss | A, B and C with either calendar |
| ---: | ---: | ---: | ---: | --- | --- | --- |
| 2 | 325 | 326 | 327 | Complete | Fall 476 | All complete |
| 5 | 31 | 32 | 33 | Complete | Fall 462 | All complete |

Both loss branches in D reproduced the [entire measured history and
evaluation](evidence/falls.json). On block 2 the first joint violation
appeared at sample 466, then tilt at 467 and drift at 474. On block 5
tilt crossed its limit at 449, followed by joint excess at 453 and
drift at 456. The lost command can change the outcome hundreds of
intervals later. These two selected histories establish sensitivity
under the simulator and prescribed clocks. They give no frequency
estimate for new resets.

## Was the second solve needed?

I also [fixed the calendar](sensitivity.py) across all eight resets.
I removed host variation and the entry holds, kept the assigned
reply losses at 31, and allowed every computation to start. Each
retry saw the full logical budget. I checked that A and the selective
arms agreed up to their first different issue. With no intervention,
they had to agree throughout.

A, B and C each finished all eight. A had 16 numerical vetoes after
startup. C qualified 14 alternatives. These are different trajectories.
D finished six. It fell on blocks 5 and 7. In live block 7 the guard
had stopped the run after 132 intervals. The exploratory fall leaves
that original outcome unresolved.

For each accepted retry I [evaluated both vectors](evidence/sensitivity.json)
on the same objective and measured the proposed force margin at
each loaded contact. The margin is 0.42 Fz − max(|Fx|, |Fy|) for
points carrying at least 1 N in that vector. A change in load can
also change which points enter the minimum.

| Fixed calendar | Accepted retries | Range of second cost minus first | Minimum original margin | Minimum retry margin |
| --- | ---: | ---: | ---: | ---: |
| B | 8 | −0.1074 to +0.0200 | 0.886 N | 2.771 N |
| C | 14 | −0.0915 to +0.0127 | 0.000003 N | 4.185 N |

The original point failed a row. A lower cost at such a point is
no evidence of a better admissible solution. The forces are predictions
inside the optimization. They cannot certify measured traction or
future stability. In block 4 the first C rescue changed the issue at
326 and the applied drive at 327. Tray height eventually differed
from A by as much as 12.19 mm. Both completed inspection.

These comparisons leave the adequacy of the objective open. The
[controller](../ricci_brain01/ricci_brain/control.py) prices tracking
errors at the current solve. The observed losses ask a longer question.
On these exposed pairs, when do the predicted support forces and the
simulated contact response first diverge enough to distinguish the
future fall? Measure that before proposing a new cost or margin.

## Clock probes

All 25 retries in the measured panel had substantial time left.
I therefore [reconstructed trial 10](edge.py) up to its first C retry
at 349 and measured one worker call at a time. Each probe had the same
incoming primal, estimate and first solution. The clock starts at that
call. A real wait held one stage until the assigned age. The probe ends
before sending a reply, with no claim about receiver latency, worker
reuse or subsequent task completion.

| Hold point | Minimum age | Call elapsed | Result | Next primal |
| --- | ---: | ---: | --- | --- |
| None | — | 5.14 ms | Retry qualified | Retry |
| First check | 16.5 ms | 16.83 ms | Insufficient reserve | Original |
| First check | 20.5 ms | 20.76 ms | Deadline expired | Original |
| Before solve | 17.5 ms | 17.77 ms | Skip after setup | Original |
| Final check | 19 ms | 19.21 ms | Fallback | Retry |
| After solver return | 41 ms | 41.37 ms | Fallback | Retry |

The [last wait](evidence/edges.json) occurs after PIQP has returned.
It tests a delayed worker. PIQP ran to completion.
The [pinned solver probes](evidence/screen.json) established an OSQP
time-limit return and a PIQP iteration limit. B sets the OSQP timer
from the remaining allowance at the first check. Both B and C check
time again before launch and after qualification. Setup, time inside a
native call and descheduling can consume the reserve. The deadline is
enforced at the receiver. No bound on worker return follows.
