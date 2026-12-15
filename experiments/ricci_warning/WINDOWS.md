# Can an action still change the outcome?

Development declaration after the [traces](TRACE.md) and before any
intervention. N124's measured outcomes stay fixed. In the late D cases
the left estimate lost reliable support at jobs 384, 368 and 385 just
after the task clock passed 5.98 s. Timely 7D also fell and lost that
support at 385. In the three late A controls the estimate retained
support through transfer. The policy latches a touchdown point after
three loaded packets. A loss later removes the foot's stance constraint
and sets its allowable point loads to zero. The task clock keeps
advancing. These observations motivate testing the landing target.

## Three requests, once each

* **Lower** calls the existing lower_load hand reference with its
  original 350 ms blend. It changes both palm height targets. It does
  not release the tray. Keep the original withdrawal offset.
* **Seat** adds one more copy of the existing 2 mm downward offset
  to the latched left foot target. The requested displacement is a
  control reference. It does not set simulated contact or force.
* **Search** extends the existing landing search rate of 20 mm/s for
  at most one 350 ms blend after latching. Hold the resulting extra
  displacement of at most 7 mm. Leave the latch itself unchanged.

A foot request before latching arms the change for the latch. The
same rule applies whether the request came early or late. The existing
plant_foot target operates only during swing, before 6 s. It cannot
directly adjust the latched target after this transition. Keep the
ordinary bank active. Only Lower overrides its action at target construction.
All requests use the original problem construction, solver, supervisor,
receiver, one-interval delay, motion constraints and complete evaluator.

## Grid and selection

For each D fall above run all three requests at the following jobs.

1. The next computation after the assigned late reply (32 in the
   no-miss block 7 control is an offline intervention only).
2. The first estimated task phase at 6 s and the job after.
3. The first subsequent unreliable left support and offsets 1, 5,
   15, 30, 50, 65 and 80 from it, including the zero offset.

This gives 132 branches. Also test all three requests immediately
after the miss in the three successful A controls. Regenerate all
141 trajectories from reset, comparing history through the intervention
against the exposed trace. Recompute the other 21 control histories
where needed for trigger comparisons. Report isolated successes on
the sampled grid. Never interpolate between them.

Only complete service counts. Rank actions by the number of distinct
missed D falls with at least one successful request, then by A
completions under immediate response, then prefer Seat, Search, Lower.
The timely fall can test a mechanism but cannot support a miss trigger.
Use the chosen action unchanged for every warning comparison. No sweep.

Compare the known miss, existing bank and existing loss of support,
and a simple tilt/rate/load rule on the exposed pairs. Test whether
each warning actually enters a successful window. Include sensing,
worker and communication delays in a measured test of any apparent
recovery. Do not develop a new detector if there is no reachable
window. Only advance to fresh comparison if a signal preserves a
complete task under measured costs, keeps the retained controls and
adds a successful service or avoids an unnecessary request relative
to immediate action without losing a service. A gain on D alone gives
no claim over A. Freeze any later enrollment separately.
