# Can an installed copy reproduce the state interventions?

The [study](README.md) exposed a narrow timing margin. At release 175
the filter finished in 528,209 ns with 655,667 ns available. On the same
history both runs to the solve boundary exceeded that allowance.

I will repeat both complete eight-run panels once with the installed
wheel, pinned native dependencies and a copy of the example outside the
development checkout. The two initial smoke trajectories already matched.
The repository test suite is running concurrently on the same Mac.
This is a second-process reproducibility check under local contention.
It supplies neither a second machine nor a representative workload.

Use the published input archives unchanged, including the original
filter trajectories used as references in the landing test. Reacquire
all sixteen attempts from reset. Export separate packets and read them
with an isolated base installation. Require identical assignments, action
and state digests, observations, obligation decisions and trajectory
match indicators. Compare the time available, actual update cost and
whether each operation finished within the modeled interval. Do not
require equal measured times or replace a slow trial. A changed fit
decision refutes repeatability of that timing classification across
these two executions. Agreement cannot establish a latency bound.

The original 158-trial decision and its index stay fixed. This check is
separate and cannot open confirmation.
