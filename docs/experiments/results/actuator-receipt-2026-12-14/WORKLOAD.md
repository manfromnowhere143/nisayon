# Charge the other releases too

I found a reason to challenge the isolated result. In the 180 g
receiver run that finished on the intervention schedule, the reply
at release 529 took 62,929,583 ns. The policy alone took 54,054,084 ns.
The original schedule charged that release one period.

Before the follow-up I fixed the following comparison. Use each of
the three complete late-reply receiver histories, including the smoke
run. Reuse only validation and reply durations by release. Give the
reply rule and receiver rule the same trace. After a reply crosses
an edge, skip every release while the sender would still be waiting.
Re-execute both policies and all physics from reset. Check the sensor,
state and torque prefix through the first changed output. Do not fill
an absent job with a guessed cost. Never use this exercise to estimate
how often the stall occurs.

For the 180 g history I predict that even moving reply all the way back
to validation cannot rescue release 529 with this worker and guard.
Validation took 59,457,333 ns. A rejected output plus two occupied
subsequent releases exhaust the three-refusal rule. An earlier return
would require a change before validation. If the task survives these
three losses, that explanation is wrong.

The two 220 g inputs repeat one exposed reset. This is a conditional
sensitivity test on imposed service traces. Neither a second independent
confirmation nor a measured response after changing the worker is available.
