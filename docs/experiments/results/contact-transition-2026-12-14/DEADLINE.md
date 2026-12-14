# Charge the numerical correction to the command that needs it

The [single strict solve](MARGIN.md) recovered both censored sequences in
the fixed-clock model. The full policy calls took 42.26 and 34.18 ms.
Their second solves alone took 33.36 and 27.55 ms. The real supervisor
would refuse both on this host. A successful service trajectory does not
remove that timing constraint.

I will test one simpler diagnostic on the **same two exposed failures**.
The [OSQP stopping test](https://osqp.org/docs/solver/index.html) adds
a relative term proportional to the scale of the constraint expressions.
That is a different quantity from the controller's fixed row tolerances.
Remove the relative term on the extra call. Keep the original absolute
tolerance of 1e-5, polishing, prior warm start and 2,000-iteration cap.
This also tightens dual convergence. A possible failure is that the
iteration cap arrives first. Do not waive any status, row, torque or
dynamics check. Do not search other solver settings.

Measure elapsed wall time from entry to the guarded policy update
through the additional solve and instrumentation, at the admission call.
Pass at least this elapsed time to the unchanged supervisor on that
update. End on a third refusal. Ordinary ticks retain the original
delivery model and report overruns. An instrumented host sample is
neither worst-case timing nor hardware qualification. Compare with the
original and strict approaches and retain both outcomes. This closes the
numerical diagnostic. No controller change enters the campaign.
