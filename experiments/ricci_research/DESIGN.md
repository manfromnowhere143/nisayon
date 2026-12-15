# Which part of a robot experiment can we repeat?

15 December 2026 · Research decisions extending S03, S05, S08, S13,
S17, S18 and S20–S25 of the [engineering register](../../docs/engineering/FRONTIER_2026-12-03.md).
Literature through 3 December 2026. Web documentation checked on
15 December is implementation context. The comparisons below distinguish
local execution, published results and untested alternatives.

## Keep the control boundary small

A policy call can return before the receiver has a usable command. In the
[previous receiver test](../../docs/experiments/results/actuator-receipt-2026-12-14/README.md),
a 16.783 ms policy took 24.835 ms through validation. Even a receiver
record can miss changes inside the [applied drive](../../docs/experiments/results/g1-latch-2026-12-14/README.md).
Expose proposal, validation, issued command, scheduled command and
simulated effort separately. Separate the session, simulator and evaluator.
Only the observation reaches the estimator. The supervisor consumes the
modeled duration. No simulation truth is passed back to the worker.

[Gymnasium](https://gymnasium.farama.org/api/env/) supplies a general
step/reset pattern. [LeRobot's remote contract](https://huggingface.co/docs/lerobot/v0.7.1/remote_inference)
covers action chunks, freshness and remote faults.
[Physical Intelligence](https://www.pi.website/blog/api-beta) offers hosted
fine-tuning and inference. These are credible alternatives for training,
robot clients and remote inference. Here the question is whether a
history-dependent, locally solved torque command survives restart.
Keep the actual Brain 01 call and its native types. Avoid adding a
transport or learning system until its timing and reset contract can
be tested against the receiver. No remote backend was benchmarked.

The session hashes the reset header, then each canonical release including
the previous pin and the deterministic readout. A changed input or
output changes the remainder. The expected terminal pin comes from the
caller. Wall times, machine load and process identity are outside that
equivalence. Exact file and data comparisons do not prove authenticity,
physical provenance or independence. The interface assumes local trusted
code, stable sources, a single writer and a trusted native simulator.
Only load native binaries generated locally under that trust assumption.

## Rebuild the past or copy the present

[Go-Explore](https://arxiv.org/abs/2004.12919v6) uses restoration to
revisit an earlier state. [WhatIf](https://arxiv.org/abs/2611.33745v1)
couples predicted futures through shared latent variables. The
[history audit](https://arxiv.org/abs/2609.27247v1) separates a change
of action from useful reliance on memory. These inform the comparison.
We can integrate a pinned simulator directly. There is no validated
latent physical model for this task. New releases therefore use new
measurements under the branch's own applied commands, with identical
random-generator state at the cut. This estimates no real-world effect.

[MuJoCo 3.3.2](https://mujoco.readthedocs.io/en/3.3.2/computation/index.html#the-state)
includes warm starts in the integration state. Its
[reproducibility guidance](https://mujoco.readthedocs.io/en/3.3.2/programming/simulation.html#reproducibility)
makes the state and engine assumptions explicit. The [prior inspection
contract](../ricci_brain02/OBSERVABILITY.md#continuation-and-changed-futures)
also requires controller memory, model edits, task time, queue and noise.

- The durable [recipe](evidence/nominal-300.checkpoint.json) records
  a deterministic assignment, interventions through the boundary,
  producer identity and witnesses. It rebuilds by executing the past.
  A changed recipe with a fresh checksum still has to reproduce those
  witnesses. It contains no program, saved native pointers or future
  packets. Cost grows with history length.
- A live branch copies the two native models and recreates six distinct
  data buffers from their integration states. It copies the current
  filter, solver, supervisor, delayed command, transducers, generator,
  queue, measurements and prior decisions. A naive [deep copy](https://docs.python.org/3.12/library/copy.html)
  matched early outputs but left data objects pointing to distinct
  model copies. The code now preserves model ownership explicitly.
  A checkpoint comparison before and after each sibling execution
  checks for contamination. Fingerprints cover selected memory.
  A matching continuation is stronger evidence than a matching summary.
- The fallback is a new native execution from reset. The [branch
  comparison](evidence/branches.json) uses both unmodified and altered
  trajectories. A decision, a changed force, a subsequent observation
  and task progress are four different facts.

The [phase change](../ricci_phase03/RESULTS.md) gained five net
completions but lost three. The [numerical replacement](../ricci_numerics04/RESULTS.md)
passed the captured optimization screen while losing seven or nine
existing completions. Neither is adopted. The [recovery result](README.md#what-was-checked)
preserves these limits and the original solver. Before using an intervention
in a controller, test actual release occupancy, receiver availability,
sensing age, interruption and the operation after setdown on the intended
runtime. Recheck every retained requirement and use new conditions for
confirmation. No closed reserve is an input to this study.

## Why keep separate contact probes?

[House of Dextra](https://proceedings.iclr.cc/paper_files/paper/2026/hash/18c54ed6e0cc390d750f64927dbc4e93-Abstract-Conference.html)
reports morphology-conditioned policy optimization and fabricated hands.
[Task2Hand](https://arxiv.org/html/2611.27967v1) already places regression
checks inside a contact, dynamics and learning loop. [Telescopic
fingers](https://www.jstage.jst.go.jp/article/jrsj/41/10/41_41_885/_article/-char/en)
and [dual opposition](https://arxiv.org/abs/2609.22871v1) give concrete
mechanical alternatives. [SR² Hand](https://sr2-hand.github.io/) reports
a physical check of simulation rankings. Treat its live project page as
context. No ranking transfers to our mechanism by analogy.

[EPFL](https://infoscience.epfl.ch/entities/publication/f8013182-c0ca-4073-af77-a1c7f8c757ab)
reports detachable crawling and retrieval. [Fingers as Legs](https://arxiv.org/html/2609.17172v1)
reports different skills for untethered locomotion, recovery and
interaction. [WASROH](https://link.springer.com/article/10.1186/s40648-026-00362-5)
uses onboard pneumatic actuation. A [two-robot planner](https://arxiv.org/abs/2605.17300v1)
and [decentralized object contacts](https://arxiv.org/abs/2609.17824v1)
provide comparators for mobile cooperation. We have neither two
calibrated mobile hands nor an independently measured contact-transfer
task. Test specific claims about support with ordinary repositioning,
a passive jaw and a conservative wait before attributing value to
coordination. These studies do not establish novelty.

[Feasible wrench analysis](https://arxiv.org/abs/1712.06833v4) motivates
checking contact and actuator limits together. [DexJoCo](https://arxiv.org/abs/2605.16257v2)
and [HandsOn](https://arxiv.org/abs/2610.26765v1) supply broader task
and embodiment comparisons. [Physical benchmarking](https://arxiv.org/abs/1911.01557v2)
and [NIST's methods](https://www.nist.gov/el/intelligent-systems-division-73500/robotic-grasping-and-manipulation-assembly/grasping)
motivate independent motion and effort measurements. Their scores are
incommensurate with a button press. None was run as a substitute for
the same-task controls. For the free-axis calculation compare the
[exact held-input transition](https://docs.scipy.org/doc/scipy-1.13.1/reference/generated/scipy.signal.cont2discrete.html)
to direct integration of velocity in [the tests](test_study.py).
The nonlinear comparison uses fresh [MuJoCo steps](https://mujoco.readthedocs.io/en/3.3.2/programming/simulation.html)
and both native resolutions. A simple isolated-axis calculation cannot
establish stability during coupled contact.
