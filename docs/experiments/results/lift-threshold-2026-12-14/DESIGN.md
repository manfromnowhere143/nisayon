# Which settings require another closed-loop run?

14 December 2026. I fixed this question at public source
`c5437aa416b0b2928069ca64193c19f86275d4c1` before running the change below.
This is exposed development work. It uses the [existing Lift policy](../../../../docs/experiments/ASSETS.md)
and the previously used resets 0, 3000 and 3001. It cannot supply
fresh confirmation or a deployment verdict.

## Why this change

I first tried zeroing only gripper inputs below an absolute threshold
on reset 0. The smallest nonzero magnitude before success was
0.9998190402984619. Thresholds 0 and 0.9 gave the same 44 commands
and heights for that channel. At 1 the cube had not cleared the limit
after 100 calls. Those three preliminary episodes cost 49.17 seconds
including cold imports. They did not exercise the intended question
over most of the setting range. I changed the question before testing
the full action stream.

Can the receiver repeat a nearly unchanged command for one control
period, deliver fewer updates and still lift the cube on time? The
[existing adapter](../../../../src/nisayon/engine/lift.py) executes each
action. The [earlier prefix study](../verified-prefix-2026-12-14/README.md)
avoids repeated verification of old records. Here I want to establish
the set of changes consistent with the same future **before** deciding
to use any of that future.

## Rule and task

Use headless robosuite 1.4.1 Lift with the frozen BC-RNN, single CPU
thread for Torch, episode reset, current observations and ordinary
reference clipping. At every 50 ms call, compute all seven normalized
components. On reset send the first proposal. After a skipped send,
force an update. Otherwise send exactly when the largest absolute
component difference from the last sent vector **exceeds** the
threshold. Use the binary64 value computed at the interface. Equality
holds the old command. A hold repeats the normalized input to the
controller. The simulator and recurrent policy continue at every call.
No network, queue latency, power or bytes on a wire are measured.

Use all binary64 thresholds in [0, 2]. Count full vector sends and
all policy calls to first success or 60 calls (3 simulated seconds).
Use native post-step cube height strictly above table height + 0.04 m.
This deadline is specific to this study. The original 400-step Lift
protocol remains unchanged. A useful setting must succeed on all three
resets no later than the corresponding always-send run on each, use
no more sends on each and fewer in total. Among those choose minimum
total sends, then fewest calls, then smallest threshold. Charge the
whole search. Do not tune the task after looking at the results.

## Tests that could overturn the result

* Make a new environment and reset the policy and pseudorandom streams
  for every executed representative. Start at zero. Intersect the
  decisions actually made on this path. Advance to the first uncovered
  threshold. Never substitute an earlier future after a changed input.
  Cap exploration at 192 representatives per reset. Report a remaining
  gap as unresolved. No maximality or global selection across gaps.
* Check the upper end of every discovered region in a second process
  using a separately written direct send rule. Include the last
  representable number before each strict boundary. Compare proposed
  and applied commands, send history, sampled state and observation
  digests, heights and task result exactly. For adjacent regions the
  prehistory must agree through the first changed decision. Any
  disagreement blocks a coverage claim. A digest covers listed fields
  only. The common environment and frozen code remain assumptions.
* Run ordinary always-send and fixed alternate sends. Also run a full
  direct grid, k/32 for k = 0 through 16 plus 1 and 2, independently
  of the cover. Compare the grid and a conventional path-constraint
  calculation with the same information. Directly execute the selected
  setting again on every assigned reset if one qualifies. Record every
  cost. A compact path description does not establish a cost advantage.
* Retain unsuccessful, missing and interrupted runs. Check threshold
  equality, forced updates, impossibility of a fresh decision from
  an incomplete trace, mixed source and reset, altered proposal or
  actuator input, altered height, old-future substitution and gaps.
  Check whether adjacent settings can reverse task success or increase
  sends. A monotone result is admissible.

This is a fixed, lossless, deterministic simulator question. The
parameter must have no route to the policy, dynamics, observations,
randomness or stopping rule except through the specified transport.
Conditional path reasoning, event-triggered updates and holding inputs
are established techniques. What matters here is their testable reach
in this implementation and the cost of checking it.
