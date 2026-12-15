# Can a delivered observation identify a useful request?

Development, before the trigger comparison. Inspect the first task phase
at or beyond 6 s, called T. In the exposed falls the landing confirmation
had just latched the left target. In two cases an extra 2 mm at T
worked and T + 1 failed. On late block 7, T failed and T + 1 worked.
This makes the time of first issue part of the treatment.

All rules operate on the same action selected by [the grid](WINDOWS.md).
The worker has a single outstanding job. It knows its previous reply
was acceptable and sees a nonzero fallback streak on the immediately
following dispatch. Under the [receiver](../ricci_state/trial.py) and
[loop](../ricci_timing/run.py), this identifies a lost acceptable
reply. Never infer a deadline from a veto, startup or gap between jobs.
Only the first such known loss arms the one-shot rule. Require fresh
delivered IMU, encoders and feet. Compare with unchanged behavior.

* **Immediate** requests the action on the next valid job.
* **Bank** uses the existing two-packet residual alarm.
* **Support** uses the first unreliable left contact from T onward.
* **Level** checks estimated tilt at least 0.13 rad, measured horizontal
  angular speed at least 0.03 rad/s or measured left load below 5 N on
  each job from T through phase 7.5 s.
* **Simple** uses the same three thresholds once at T. This tests the
  value of restricting the decision to the observed transition.
* **Rise** uses the absolute change in measured roll rate over the last
  two sample periods at T, at least 0.020 rad/s. Require three consecutive
  valid samples and reliable left contact loaded above 20 N at T.

These thresholds were chosen after observing the development signals.
They have no calibration or independence claim. A forecast comparison
cannot use the current QP solution before constructing the command.
None of these rules reads an unexecuted proposal as a measured response.

Score all 24 original timing cases with all seven rules. Read observations
up to the first request only. Identical histories share their verified
calculation. For a changed request use the exact matching grid branch or
execute from reset, verifying the same trigger and prefix. A false request
is one made on a complete untreated service. A missed opportunity is a
failure to complete where the same action succeeded on the sampled grid.
No request after an unobserved deadline is credited as a warning.

Among the signals preserve all originally complete services and maximize
completed missed D cases, then minimize false requests. On ties prefer
the existing support bit, bank, Simple, Level, then Rise. If no signal
can rescue a service, stop. Compare the selected rule against immediate
and unchanged behavior under actual timing on late 2D, 5D and 2A in
cyclic order. The two measured N124 falls test a claim of rescue.
The retained A control tests unnecessary response. Require a recovered
D service with the original failed history matched up to intervention,
preservation of all measured A controls and an advantage over immediate
as declared earlier before drawing any new reset. Count no unresolved
service as complete. No change to N117 or any default.
