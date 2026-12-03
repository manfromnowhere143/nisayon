# Landing semantics before predictive control

3 December 2026. Prospective development intervention; no promotion authority.

RB-02 localized two distinct problems: task-phase arithmetic crosses a contact
guard, and nine rejected QPs admit independently checked feasible points. This
experiment changes the first mechanism alone. The original Brain 01 directory
and the RB-02 evidence remain unchanged. QP tolerances, observation availability,
actuator limits, task measurements and outcome classification are frozen.

The native runner supplies a 50 Hz integer control tick. The candidate retains
that discrete clock through task progression and converts to seconds only for
continuous target interpolation. At tick 299 (5.98 s), progression waits for
three consecutive supported updates, using the original reliable-contact and
force-greater-than-20-N condition. A missing update breaks that streak. Before
confirmation, prediction is clamped to tick 299; it cannot assume future landing.
Confirmation latches the estimated contact anchor once. The command delivered
at the next control boundary may then target tick 300. Release remains governed
by current task phase, original command admission and the original task.

This explicitly changes hybrid transition semantics, not merely arithmetic
precision. It may reduce task success. A negative result will reject deployment
of this candidate; a successful development result still needs fresh confirmation.
It does not make the contact estimate physically true or resolve QP rejection.

## Alternatives and rationale

| Alternative | Assessment for this experiment |
| --- | --- |
| Existing floating expression | Required negative control; RB-02 shows 581 branch disagreements. |
| Reassociation or rounding/epsilon | Can stabilize a branch but does not define whether predicted time may assume landing. A favorable epsilon selected after outcomes would be invalid. |
| Rational arithmetic throughout the controller | Removes arithmetic ambiguity but leaves landing semantics unresolved and adds work to continuous numerical control. |
| Continuous event localization | Appropriate for continuous zero crossings; this policy receives sampled contact evidence, so an interpolated touchdown would introduce unavailable information. |
| Explicit sampled transition with integer ticks | Selected for the actual fixed-rate producer. No new dependency; causal support updates and prediction boundary are inspectable. |

This is established synchronous/hybrid engineering, not a novel algorithm. See
[ROS clock distinctions](https://design.ros2.org/articles/clock_and_time.html)
and [Modelica's clocked partitions](https://specification.modelica.org/maint/3.6/synchronous-language-elements.html).
The current Modelica development specification was also checked; no Modelica or
ROS runtime is introduced. Their documentation motivates clock separation, not
the particular 299-tick or three-confirmation physical rule inherited here.

## Frozen comparison

Run both producers on all 34 already exposed RB-02 configurations, each from
reset through its own downstream physics. Eight nominal cases, two fault controls,
18 scheduled action/time cells and six contact variants remain separate strata.
Report every outcome, censoring, command admission, task-clock behavior, applied
torques and measured execution costs. These are deterministic development cells,
not a deployment population or untouched confirmation set. No tuning on outcomes.

The corrected sampled-clock obligations are checked independently from the
producer. Every episode must retain source bytes, model, input assignment and
raw physical trajectory. Both source variants are frozen before execution.
The 34 legacy trajectories are compared with the retained RB-02 records when
available; reproduction is separate from the treatment's outcome. Report exact
and numerical agreement separately. A source or input mismatch invalidates the
comparison. Resource exhaustion retains partial results.

The candidate remains an isolated research source variant. An eventual qualified
implementation should make the phase-clock interface explicit in the controller;
materializing a frozen source variant is not a deployment architecture.
