# N124 confirmation plan

15 December 2026 · G1 simulation · Frozen before drawing new resets

**Can a second solve rescue a full service within the original 20 ms?**
The [development choice](NUMERICS.md) fixes the trigger, 300-iteration
continuation, PIQP bridge, time reserves, state treatment and worker
behavior. The original objective, cone, row tolerances, torque limits,
dynamics checks, supervisor, fallback and three-refusal rule remain in
force. The receiver still requires validation by the original edge.
A selected torque takes effect one control interval later.

A uses OSQP and fallback. B adds the conventional continuation. C adds
selective PIQP. D uses PIQP on every service QP. The common fixture
initialization precedes dispatch. No shadow arm or archive work enters
confirmation.

## Enrollment

Draw eight distinct unsigned sensor seeds in the upper half of the
32-bit range, without screening them for failure. Exclude all previous
draws known to the timing studies, including the N122 and N123 panels.
Record the plan before the first service. Pair each reset and exogenous
disturbance across all four arms. Execute serially in the order below.
Each arm occupies each position twice. Shared host variations are live.

| Block | Sole friction | Disturbance | Execution order |
| ---: | ---: | --- | --- |
| 0 | 0.60 | Ordinary | A B D C |
| 1 | 0.65 | Delayed reply | B C A D |
| 2 | 0.60 | Reduced budget | C D B A |
| 3 | 0.65 | Both | D A C B |
| 4 | 0.65 | Ordinary | C D B A |
| 5 | 0.60 | Delayed reply | D A C B |
| 6 | 0.65 | Reduced budget | A B D C |
| 7 | 0.60 | Both | B C A D |

Hold the reply at tick 31 to a minimum age of 22 ms for the delayed
condition. For reduced budgets delay worker entry at ticks 347 and
379 until at least 14 ms after release. An unstarted job or earlier
stop can prevent exposure. Retain it. Apply the same friction to all
eight sole contacts. The controller retains its original 0.42 cone.

## Evaluation

Use the existing plant and evaluator from reset through setdown,
withdrawal and inspection. Only supported completion counts. Retain
violations, unresolved motion, all late replies, missed starts, guard
reasons and every fallback. Record job costs through receiver validation
and worker availability. Repeat native computation under every measured
calendar, including each recorded budget decision. Any missing attempt,
interrupted acquisition or replay discrepancy withholds the decision.
Do not replace a run.

For each pair report wins, losses, ties and the difference over eight
resets. Report the range after dropping one reset and the range allowing
unresolved motion either outcome. These are sensitivity ranges for
this small panel. The 20 ms intervals are dependent.

To deserve another test require two or more paired task gains over A,
no paired loss, both ordinary services complete and no evaluator
violation. For B or C require at least two of those wins to have a
matched first applied rescue. At that opportunity A must have a timely
row veto with identical prior physical and command history, current
sensor, drive, estimate, incoming primal and primary solve diagnostics.
D changes the first service solve and has no selective trigger.

Among qualifying arms require no paired task loss to any other
qualifying arm. Prefer B, then D, then C on equal task outcomes.
With crossing losses return unresolved. A qualification only earns
another test. Controller defaults and physical milestone N117 stay
unchanged. Revisit objective adequacy, support margins and closed-loop
sensitivity if row acceptance improves without full-task gains.
