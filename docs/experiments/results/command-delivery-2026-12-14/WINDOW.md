# What does one late job cost?

I froze this extension after the [fixed screen](DECISION.md) and the
three injected controls, while the measured screen was running.
A modeled one-nanosecond overrun restored both old unresolved stops
when it struck the last retry. The same overrun at tick 120 on a
different case left enough time to finish. The fixed screen also showed
that both selective strategies completed the two exposed failures.
I want to separate the cost of one interruption from the choice of
when to spend the remaining attempts. This is a new development question.
It cannot reopen the confirmation gate.

## A prediction before the interruption

Take a periodic nonpreemptive worker with period P, a discard rule for
a job longer than P and a skipped release whenever the worker is still
occupied. Let r be the supervisor's consecutive refusals immediately
before the job. A late job of duration D takes away its own output
and the following releases strictly before D. The number of unavailable
outputs in this block is therefore ceil(D/P) for D > P and zero otherwise.
At an exact multiple the worker is free at that edge.

If the supervisor expires on its Bth consecutive refusal, the local
budget for losing slots is B − r − 1. For B = 3, a job of P + 1 ns
costs two. One or more prior refusals already force expiry in this
window, conditional on reaching the required edges with no earlier
physical termination. At zero prior refusals the same interruption
leaves a chance to issue the following command. A later refusal or a
physical failure can still prevent completion. This counting result
uses the [specific slot contract](DECISION.md#delivery-contract).
It is not a general stability theorem.

## Matched test

Use the entire three-refusal suffix on each original exposed failure,
ticks 311–313 for the software-only 180 g case and 330–332 for the
joint 220 g case. Freeze one release at 20,000,001 ns at a time. Hold
all other durations at exactly 20,000,000 ns. Compare original, dense,
immediate retry and last retry on all six schedules, including the
two previous positive controls. Reacquire every case from reset.
No search, new seeds, cost refund, hardware or new timing measurement
claim. The fixed-arm evidence [pin](fixed.nisayon.zip) is
`f727321abcb8ed8020e56342d059b98ca5ed8e3c1dacb1774f00887b2a9aef5f`.

Predict forced expiry from **only the corresponding nominal prefix**
on each method. Require identical initial, sensor, command, integration
and task histories through the interval in progress. Require every
predicted expiry absent a competing earlier stop. Check both the
first available command and the remaining task from regenerated physics.
A method preserves this finite service requirement only if it completes
all six schedules. Report disagreements, extra and replacement solves
and matched losses. If timing position makes no difference, retain the tie.
Even a perfect result here would leave actual clock qualification separate.
