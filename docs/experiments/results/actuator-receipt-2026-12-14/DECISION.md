# Can the receiver still use a command when the sender is waiting?

14 December 2026 · Decision before the new acquisitions

The [previous test](../command-delivery-2026-12-14/README.md) ended its
timer at policy return. In those exposed simulations the last numerical
retry averted a third refusal on the 180 g controller change at release
313 and on the 220 g joint change at 332. A late result at either release
could cost the whole task. I cannot tell from a policy timer whether a
receiver checked either command in time. Both historical trajectories
are now development inputs.

## A test that could change the decision

I will retain the 20 ms edge, existing OSQP controller, last-opportunity
PIQP rule, fallback limits, 4 ms modeled sensor latency and task through
inspection. A second local process will prepare the bounded fallback,
check each proposed output and return an identifying receipt. I will
measure from the handoff of the simulated input to the sender through
validation at that receiver and through the checked reply at the sender.
No observation from a future step may enter the controller. The receiver
cannot choose a trajectory from its task score.

1. Measure all eight exposed reset and configuration pairs with the
   receiver deciding readiness. Skip every release crossed while the
   synchronous sender awaits the reply, including after a timely receipt.
2. At the two exposed retries introduce a single transport stall either
   before validation or after it. Hold that phase until at least 23 ms
   after local handoff. Compare two protocols. One requires a reply by
   the edge. One lets the receiver use an already checked proposal. Both
   charge occupation through reply. Use a fixed one-period schedule
   elsewhere in this intervention to isolate the one release. Keep all
   actual timings as separate observations. Rotate order, compare state,
   command, sensor and proposed bytes through the intervention and
   re-integrate every suffix. Match occupied slots before attributing a
   difference. A guard stop leaves the remaining task unobserved.
3. Reassess the very same records using the honest sender interval from
   dispatch to checked reply. Then hide clock alignment, allow a 100 ppm
   relative rate envelope as a sensitivity assumption and test what
   ordered receipt times alone recover. Use local monotonic time as the
   reference for these records. Count errors, undecided cases and jobs
   where policy timing would give the wrong answer.

The value hypothesis fails on this frame if receiver timing resolves no
extra decisions, disagrees with the measured reference or supplies no
useful task opportunity. A competent receiver with the shared clock
gets exactly the same information. There is no expected advantage over
it. Neither a modeled fallback nor a software receipt proves delivery
to a motor. Report even a late backup and withhold a timing claim when
one is needed. Keep confirmation closed.

## Why this boundary

I used the [ECRTS cause and effect analysis](https://doi.org/10.4230/LIPIcs.ECRTS.2023.10)
(abstract) to separate end-to-end propagation from a single callback.
The [2026 deterministic ROS 2 study](https://arxiv.org/html/2606.09203v1)
describes ordering work in logical time and experiments with Autoware.
Here a deterministic integration schedule is useful for paired interventions.
It cannot measure the trip to another process. The [Python clock contract](https://docs.python.org/3.12/library/time.html#time.monotonic)
supports a shared monotonic epoch on this host. I use the integer clock,
retain both processes' observations and make no symmetric-delay assumption.
This is a local socket and a CPU simulation. I did not execute ROS 2, a
device bus, physical commissioning or deployment on the intended controller.
