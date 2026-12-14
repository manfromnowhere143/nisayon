# Which part of an actuation interval must the record preserve?

14 December 2026 · Protocol before the G1 interruption runs

In the [blocked receiver](../actuator-receipt-2026-12-14/OUTAGE.md)
comparison, preparing the fallback at the input covered all three edges.
The simulated supervisor still supplied every torque. The older reader
checks which vector the adapter wrote every 20 ms. This tells me little
about a loss of drive *inside* those 20 ms.

I checked the installed G1 model. There are 29 direct joint motors with
unit transmission, no activation state and one actuator group. One
integration step lasts 2 ms. With a nonzero input, toggling that group
off for a step suppressed generalized actuator force and left the control
array unchanged. I will test whether the placement of such an interruption
can change the evidence for a tray task. This is a constructed fault in a
simulator. I have no observation of a physical drive losing power this way.

## Give the coarse record a strong test

Index the ten equal steps 0 through 9. Hold the first and last on. In
the eight interior steps allow an intact or disabled group. Enumerate
all 256 masks. Group them by the three exact sums

    m0 = number of disabled steps
    m1 = sum of their indices
    m2 = sum of their squared indices

Under a constant nonzero requested torque, equal triples imply equal
vector impulse and equal first and second time moments of the piecewise
constant actuator contribution. Integrating t or t² over a step gives a
polynomial of at most that degree in its index. These observables are
unusually strong for a coarse record. They still omit some order.

There are nine ambiguous classes of two masks each. I will run all
eighteen masks and an intact control in each of two histories. No search
over fault magnitude. The otherwise identical reset, observations,
commands, application history and physical state must agree through the
beginning of the intervention. The controller cannot see the fault flag.
Reintegrate the plant, future observations and policy from reset in every
arm. Keep the original service durations as timing interventions only.
No additional fresh confirmation or hardware operation.

* **Recovery.** Use [boundary](../actuator-receipt-2026-12-14/boundary.nisayon.zip)
  trial 2 at 180 g. Perturb interval 531, which applies the fallback
  from 530 while the sender has a new opportunity at 531.
* **Retry.** Use [workload](../actuator-receipt-2026-12-14/workload.nisayon.zip)
  trial 5 at 220 g. Perturb interval 333, which applies the numerical
  retry from 332 while the sender is still occupied.

Preserve the original sensor schedule, controller, three-refusal stop,
task, setdown, parking and inspection. Compare with the complete nominal
trajectory of each parent. Record the input written at each interval and
the actual generalized actuator contribution at each integration step.
The [MuJoCo code](https://github.com/google-deepmind/mujoco/blob/3.3.2/src/engine/engine_forward.c#L472-L496)
applies transmission and joint limits after actuator force calculation.
I use the mapped generalized force, with a check on the [runtime group
switch](https://mujoco.readthedocs.io/en/3.3.2/modeling.html#group-disable).
Other transmissions, integrators, delayed actuators and unknown effects
require separate evidence.

## What would change my decision?

Count pairs with different task verdicts and report every member,
including guard stops. A supported versus rejected pair refutes a
common verdict from these interval summaries alone. A supported
versus unresolved pair demonstrates lost evidence, without proving
failure. If all pairs agree, report that negative result. A difference
in state alone cannot support the task claim. Later task sensors can
still distinguish the histories. The challenged record ends at the
intervention and does not contain those later signals.

Compare full ordered measurement, an eight-bit loss mask, boundary-only
observation and the three moment sums. Given the sums, ask which single
extra step observations resolve all remaining aliases. Charge the sums
too. For a new binary logger, retaining the eight bits is the simpler
baseline. A single additional bit is interesting only for a system
that already preserves exact moments under this model.

The [equal-power-sum construction](https://users.rowan.edu/~nguyen/papers/new-proof-prouhet-tarry-escott.pdf)
is classical. The [test cover problem](https://arxiv.org/abs/1204.4368)
supplies the pair-separation criterion. [Timing-pattern analysis](https://tik-old.ee.ethz.ch/file/2c5e7694cd529f9208b794fd452abdf0/DeadlineHitMissPattern.pdf)
already considers which sequences of misses are possible. I used these
as method references, without applying a linear stability theorem or
running author software. The experiment asks a narrower question about
a specific mechanism, crossed with two retained nonlinear trajectories.
