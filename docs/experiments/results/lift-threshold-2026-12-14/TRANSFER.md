# Does the selected interval transfer?

This follow-up is separate from [the three exposed resets](DESIGN.md).
I chose it after the primary analysis and before reserving or observing
these additional conditions. The [primary archive](lift.nisayon.zip)
has SHA-256 `f1d7a990a04b66c30b694dc5cec80ab6b0adc093cce707cc2a989246208f3770`.

Lock the minimum-update threshold `0.04645225405693054` and the
direct grid choice `0.03125`. Preserve the policy, timing, 60-call
limit, exact trigger semantics, first-completion rule and thresholds.
Compare these two settings, always sending and sending on alternate
calls on the same 32 additional development reset seeds 220000–220031
inclusive. Rotate the four-arm order by one position per seed. Run
each arm from reset with the direct sender. Complete all conditions
regardless of early results. No reselection or exclusions. If execution
or evidence fails, preserve the attempt and withhold support.

The same rule applies to each alternative. It must finish every reset,
use no more calls or sends on each than always-send and reduce total
sends. Report each missed completion, newly completed case, completion
delay and excess send count separately. A reference that does not
finish uses all 60 calls. Finishing later on even one previously
completed reset refutes the no-delay claim. No aggregate can waive it.

Check distinct assignments against the existing Lift consumption history
and shared reservation store. Record the declaration and terminal start
before any test observation. These are additional development conditions
selected by the author. Seeds and separate launches do not establish
statistical independence or protected external evaluation. The test
does not support population, safety or physical deployment claims.
