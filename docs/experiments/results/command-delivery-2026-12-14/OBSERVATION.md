# What can the controller keep without an action?

The [crossed study](MEMORY.md) isolated one failure from the solver's
initial point. The 16 returned trials are [pinned](carry.nisayon.zip)
at `8dab7b5fef1565456b9b5d46d12acc547257238b18b5845cbe01511e6d2711b4`.
At tick 175, updating the other worker state while keeping the earlier
initial point reproduced the completed trajectory. Keeping earlier
worker state with the new point reproduced the fall. At ticks 200 and
378 the mixed arms matched neither endpoint. A reduced intervention has
to explain the actions as well as the final outcomes.

[Schenato and colleagues](https://people.eecs.berkeley.edu/~sastry/pubs/Pdfs%20of%202007/SchenatoFoundations2007.pdf#page=1)
model loss of observations and loss of actuator packets separately. I
read the model and compensation alternatives in the paper. Its stochastic
network assumptions and control results do not settle which update to
keep in this nonlinear controller. I use the actual [contact estimator](../../../../experiments/ricci_brain01/ricci_brain/estimator.py)
and its [caller](../../../../experiments/ricci_brain01/ricci_brain/policy.py).

## A smaller intervention

Use the same four histories. At the release after the selected overrun,
skip command computation under the ordinary skip rule. The independently
available supervisor still supplies bounded continuation. Once the worker
is free in that interval, give it the latched sensor packet. Compare
marking the packet seen with marking it seen and updating the contact
filter. Do no generalized prediction, belief update, phase advance or
solve in this interval. Require the previous solver point, supervisor
memory and refusal count to remain unchanged by this extra computation.
Log the actual cost of validating and processing the input, with external
recording excluded. Reverse arm order on alternate cases.

This is a fixed timing experiment. Retain the historical durations through
the selected late job, then give subsequent command jobs 10 ms as in the
skip arm. Test **separately** if the measured state update fits before
the next release, with no allowance for dispatch. Keep overshoots in the
denominator. Such a trace cannot support timely execution. There is no
second controller, discarded full solve, resampling or free restart.
Cases with two entire unavailable releases expire under this rule. No
estimator update is offered as a way around that stop.

The timestamp-only arm should reproduce skip exactly. I predict that
updating the filter will reproduce the entire trajectory of the arm
that kept updated worker state and the earlier solver point. Check every
retained integration state, sensor, command, task sample, termination
and obligation. A single mismatch refutes this equivalence for the panel.
Inspect any changed decision separately. This tests sufficiency on four
exposed histories. It cannot establish necessity or universal priority for
filter updates over a fresh admissible command.
