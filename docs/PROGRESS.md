# Engineering progress

## 16 December · the next sample was already waiting

I [timed the loop](../experiments/ricci_schedule/README.md) between
two consecutive commands. I held the loop after it queued the next
sample. The hold targeted 42 ms from release. The next deadline
passed at 40 ms. Moving the hold before capture or to the return
from the wait also cost the next command.
All six simulations finished. The original stop remains unexplained.

Of [40 starts](../experiments/ricci_schedule/MEASUREMENTS.md), 36
finished and 22 also covered every deadline. One run stopped
before the planned worker delay. I kept that attempt and corrected
the signs for pairs that ran in reverse order. The staged wait stays in place.

## 16 December · a command before the driver read the sample

I [delayed the input driver](../experiments/ricci_receiver/README.md)
and measured when the receiver could actually choose the fallback.
The same 29 torques were available before the driver's read on all
three direct trials with the 22 ms hold. In one matched pair the
entire tray motion agreed. The backup reached the receiver more than
22 ms earlier on the direct path.

[31 of 45 simulations](../experiments/ricci_receiver/MEASUREMENTS.md)
finished inspection. Seventeen also had a command available at every
edge. All 14 stops remain unresolved, including three overlapping
system sleep. Direct access lost ordinary and worker-delay comparisons.
I kept the existing controller. On one stop with uninterrupted backup
coverage, the [three late replies](../experiments/ricci_receiver/LOSSES.md)
changed the later numerical decisions. Two integration steps gave the
same completion total and different failed schedules.

## 15 December · which command was ready

I [followed the selected command](../experiments/ricci_service/README.md)
through the next simulated latch and sensor reading on 99 recorded
services. Three completed tasks had a late fallback. In a new comparison
on one exposed reset, delaying a reply changed the choice at job 325,
the drive at 326 and the sensors at 327. Both pairs finished inspection.

A [smaller integration step](../experiments/ricci_service/README.md#does-the-landing-decision-survive-a-smaller-step)
changed which landing corrections worked. The only retained-controller
interruption preceded an available landing target. The existing solver
continuation finished that one case in controlled time. The original
controller also finished at the other three resolutions. No policy
advanced. The next question is whether an independent receiver can
still get a valid encoder sample when the driver wakes late.

## 15 December · when the landing target could still change the task

I [reconstructed 24 histories](../experiments/ricci_warning/README.md)
from three exposed G1 resets. Full PIQP lost reliable left support
in all four falls. The bank's alarm came after the successful request
times. I compared three changes on 141 branches and kept a 2 mm
landing correction fixed across seven response rules.

On the [measured worker](../experiments/ricci_warning/MEASUREMENTS.md)
a single check at transfer and immediate response to the missed job
saved the same two services. The earlier request waited for landing.
The three OSQP controls stopped on timing losses, so I ended the study
before fresh enrollment. [Compare all nine attempts](reviews/progress-2026-12-15/README.md#when-did-the-correction-reach-the-joints)
or [replay the histories](../experiments/ricci_warning/REPRODUCE.md).
The controller and N117 remain unchanged.

## 15 December · recovering a command inside the original deadline

Each of the [six earlier proposals](../experiments/ricci_recovery/README.md#why-ricci-refused-the-command)
met the global primal test but missed the right ankle tolerance.
I tested one OSQP continuation and one selective PIQP retry against
the existing fallback and full PIQP. The controller processed each
observation once and qualified every returned vector in original units.

On [eight paired G1 resets](../experiments/ricci_recovery/README.md#eight-paired-resets)
OSQP continuation recovered six commands and selective PIQP twelve.
Both finished the same six services as fallback. Full PIQP finished
five with two falls. Seven services remained unresolved. In a
[controlled follow-up](../experiments/ricci_recovery/FOLLOWUP.md)
restoring one late reply prevented each fall. No policy advanced.
[Reproduction](../experiments/ricci_recovery/REPRODUCE.md) covers
solver diagnostics, receiver timing and regenerated motion.

## 15 December · which deadlines mattered?

Two [G1 controller calls](../experiments/ricci_deadline/DIAGNOSIS.md)
each took about 32 ms. Thread CPU differed by 25 ms. On a separate
[comparison of worker schedules](../experiments/ricci_deadline/README.md),
yielding during archive verification eliminated missed starts.
Batch completed six services, fixed four and budget five on six paired
resets. All twelve requested checks finished on time. No policy advanced.

The [interrupted runs](../experiments/ricci_deadline/FOLLOWUP.md)
ended in nine timely vetoes. Each rejected vector exceeded the same
lower bound on right ankle roll acceleration. A second computation
found a vector within every row tolerance for each of the six distinct
systems. These were offline checks. No alternative torque was applied.
[Reproduction](../experiments/ricci_deadline/REPRODUCE.md) includes the
25 measured runs and the six exploratory trajectories.

## 15 December · what does a rejected command leave behind?

A late command never reached the simulated robot, but its solution
could still initialize the next solve. On [one exposed reset](../experiments/ricci_state/DEVELOPMENT.md),
restoring the earlier vector let Ricci finish the tray service.
So did starting every solve cold.

I [compared five policies](../experiments/ricci_state/README.md) on ten new
resets. The worker had to receive the decision and resolve its state
before taking another job. Restoration finished eight services. Feedback
alone, clearing after rejection and always starting cold each finished
nine. All five finished ten under the assigned timing alone. I kept the
original controller. The [eight interruptions](../experiments/ricci_state/MEASUREMENTS.md#eight-terminal-sequences)
show where to look for lost time.

## 15 December · what changes the recording requirement?

I [compared two schedules](reviews/hold-2026-12-15/README.md) for
the same 80 ms hold. With one loss and the stated uncertainty,
five planned readings can hide a 25-unit difference in the peak.
Nine reduce it to 15. The requested resolution was 16. This example
shows what to check before collecting a record. A physical case
still needs its own timing, error and rate evidence.

## 15 December · did the pair start together?

I [compared the two recorded starts](reviews/paired-states-2026-12-15/README.md)
and checked the state entering every step of the exposed Lift simulation.
The rc9 screen caught ten damaged controls that rc8 had allowed through.
The full evaluator already withheld acceptance on all ten. The [physical
question](reviews/paired-states-2026-12-15/HOLD.md) still needs a matched
corrected placement. I derived when a single reading could settle a
continuous hold under a stated rate bound.

## 15 December · how much could a better test change?

I [bounded the power of any rule](reviews/paired-limits-2026-12-15/README.md)
using the same 300 observations and controlling the same false approvals.
At 12% disagreement on independent retained checks the bound is 59.601%.
The 80% requirement is out of reach. A later 750-pair calculation clears
the hardest model by a small margin and supplies no evidence of savings.

## 15 December · a loss outside the sample

I [checked the paired starts](reviews/verification-2026-12-15/README.md)
after reducing the translation command by 5%. Eight sampled starts
agreed. Another six lost early lifts and one more failed in the required
32. An exact early stop matched the exhaustive panel with fewer checks
than guarded reuse. The [installed suite](reviews/verification-2026-12-15/COMMANDS.md#installed-results)
also caught two readers that assumed the package sat inside a checkout.
The corrected source is 0.3.0rc8.

I then [compared four stopping rules](reviews/paired-2026-12-15/README.md).
The fixed score met its error bound under independent pairs. No rule met
all the decision-quality requirements. With copied resets the first
alarm could arrive after a false approval. [Inspect both results](reviews/progress-2026-12-15/README.md).

## 15 December · what the original record can establish

The [whole-change review](reviews/decision-2026-12-15/README.md)
caught four damaged records. The [coverage screen](reviews/coverage-2026-12-15/README.md)
matched a direct scan on 11 missing or damaged observations. The
[UR5 table](reviews/decision-2026-12-15/EXTERNAL.md) covers the
uncorrected robot. A matched corrected placement would change what
we can ask of it.

## 14 December · a clock for the observation

I [compared two readers](experiments/results/g1-observation-2026-12-14/README.md)
on a single hold in the G1 tray task. One timed sample complemented
three exact summaries on all 19 development histories. At ±1 ms the
same sample could no longer distinguish the first fall from a completion.
The simpler reader matched the complete set of explanations. The
[installed example](../examples/qualification/g1_observation/README.md)
lets another engineer inspect that ambiguity without running MuJoCo.

## 14 December · inside the command interval

I [recorded the simulated drive](experiments/results/g1-latch-2026-12-14/README.md)
at every integration step. Two pairs of interruptions led to opposite
decisions despite identical time moments within each pair. The installed
repeat reproduced the four outcomes. Refining the disputed interval
preserved one difference and removed the other. Moving the interruption
one interval in either direction removed both. All tests used exposed
conditions and imposed service times.

## 14 December · the input to the fallback

I [withheld one proposal](experiments/results/actuator-receipt-2026-12-14/OUTAGE.md)
in the 180 g simulation. The serial receiver prepared one fallback
in time. It waited while the next two inputs arrived. I compared a
second process with the same calculation directly at the sensor input.
Both paths met all three deadlines in the source run and the installed
repeat. The task still stopped. The next test
needs evidence that the input stream itself survives the interruption.

## 14 December · a second deadline

I followed a command beyond the controller. In one ordinary G1 run
the policy took 16.78 ms and validation took 24.83 ms from handoff.
The robot still finished. I also saw a timely validation followed
by a late reply. In [matched simulations](experiments/results/actuator-receipt-2026-12-14/README.md#charge-every-release)
using validation let the robot continue on three recorded schedules.
Two finished, both on the same 220 g reset. On the 180 g reset a later
delay exhausted the remaining refusals. The next correction must also
leave enough time to start another job.

## 14 December · after a late command

I traced two numerical stops to solutions outside the controller’s
original row limits. A second solver recovered both exposed tasks on
a fixed clock. Waiting for the last opportunity reduced the extra
solves from 22 to two, then lost four of six tasks when I moved a
single delay. In the [measured comparison](experiments/results/command-delivery-2026-12-14/README.md)
every late call was on a job without a retry. I kept fresh confirmation
closed.

A late output and its sensor reading have different consequences.
I varied what the controller kept, with the same temporary torques.
Processing one reading separated a fall from a completed inspection.
A [smaller update](experiments/results/command-delivery-2026-12-14/OBSERVATION.md) predicted
three of four trajectories. The fourth depended on [when the controller
recorded the left foot position](experiments/results/command-delivery-2026-12-14/LANDING.md).
Those two runs finished with different actions. The 158 original trials
retain the failed prediction. On an [installed repeat](experiments/results/command-delivery-2026-12-14/INSTALL.md)
the filter time at 175 went from 0.528 to 0.800 ms against a modeled
0.656 ms allowance. The same simulated result survived that timing
failure because the experiment imposed its command schedule.

In [48 further simulations](experiments/results/command-delivery-2026-12-14/AUDIT.md)
I isolated inertial prediction from the foot correction. Advancing the
estimate with the previous inertial reading sufficed at 175. My prediction
that the timestamp control would fall again at 174 and 176 failed at
both releases. The reader now checks issued retry torques against the
recorded numerical problem. Six inconsistent copies passed the earlier
review and fail the new checks.

## 14 December · a better lift can still leave the next task open

I extended the G1 simulation past setdown and kept the controller, estimation
and pending command state intact. Changing contact and control separately
missed a joint failure. A different pair gained more than 9 mm on both
development resets. The [live sequence](experiments/results/contact-transition-2026-12-14/README.md#live-history-and-fresh-conditions)
kept that pair after the next proposal fell. One reserved test stopped
with the tray still attached. The engine preserves the last observation
separately from the development decision.

I traced three consecutive refusals to the constraint checks. A stricter
solve recovered both exposed stops in a fixed-clock comparison and exceeded
the host timing budget both times. On a separate [station comparison](experiments/results/contact-transition-2026-12-14/README.md#a-wider-range-can-still-lose-a-frozen-rule),
a frozen command rule lost support even though the best available radius
improved. Reserving margin and the ordinary rule tied on a third panel.

## 14 December · what a writer can reuse

The earlier conventional script was faster. I measured where the persistent
writer spent its time and found that replaying 143 receipts took 296 ms at
the median. Reading and comparing their bytes took 4 ms. I kept the byte
check, retained the derived state in one process and repeated the fixed
sequence in all six orders of three strategies. The [session](experiments/results/verified-prefix-2026-12-14/README.md)
cut median time from 4.922 s to 2.310 s with all decisions unchanged.
It still executed all 63 trials and used more memory.

I also constructed [two histories](experiments/results/verified-prefix-2026-12-14/README.md#two-valid-endings)
with the same accepted parent and final confirmation. One contained a
rejection, the other a missing measurement. Each archive refused the
other checkpoint. Keeping the controller alone would lose that distinction.

## 13 December · what survives a succession of changes

I tested whether a controller could get closer to the target with every
change and still violate the original speed requirement. In the
[guided slider experiment](experiments/results/succession-2026-12-13/README.md),
the third proposal did exactly that. It added 32.51 mm/s to its predecessor’s
peak speed and 153.47 mm/s to the original on the repeated reset. The
allowance was 140 mm/s. Two changes advanced, two failed and one stayed
unresolved. The second controller passed the reserved confirmation panel.

The [writer](../src/nisayon/engine/succession.py) retained an interrupted
trial and recovered after a full reset. The [reader](../src/nisayon/engine/succession_review.py)
reconstructed the sequence without the controller. An optional solve from
the recorded commands matched every available output on this machine.
The [later comparison](experiments/results/succession-2026-12-13/PANELS.md)
used only exposed conditions. It found four velocities where the fifth
proposal missed the required gain.

The conventional script agreed on every fixed decision and ran faster.
The next engineering question is how much earlier evidence the writer can
avoid rechecking while still detecting an omitted stage or a stale parent.

## 13 December · what an early decision costs

In the [inspection comparison](experiments/results/sequential-audit-2026-12-13/README.md),
five methods reach six supported, four rejected and six unresolved decisions
on the same 16 cases. Stopping when the remaining labels cannot change the
answer uses 320 new labels. Both statistical implementations use 247.
On a separate eight-episode frame the statistical rule can accept after
five successes and miss three failures. Keep the example. Use deterministic
stopping when the complete review must agree.

The [installed SDK and CLI checks](reviews/sdk-cli-publication-2026-12-13/README.md)
found an ambiguity before any experiment ran. Both commands now distinguish
the tested malformed declarations from a valid rejection, including when the
invalid field belongs to the confirmation case.

## 13 December · acceptance does not compose across upgrades

The [combined-change study](experiments/results/compound-change-2026-12-13/README.md)
uses the existing SDK and keeps all 72 assigned records. Each of three workflows
returns 19 adoptions, one rejection and four unresolved decisions. Nisayon and
the competent dependency workflow select the same checks; every arm makes
46 analytic observation calls. Fixed-reference reuse saves checks but no
observation, and complete owner cost is unmeasured. Keep the runnable example;
the result does not justify another selector.

The [finite addendum](experiments/results/compound-decision-proof-2026-12-13/README.md)
executes the existing identification engine on eight exposed joint-state cases.
It checks 156 constraint orders, retains shared-bias ambiguity, refuses empty
feasible sets and keeps confirmation and interval obligations separate from
model identification. These are software and mathematical controls, not physical
or independent scientific validation. The [research assessment](engineering/COMPOUND_EVIDENCE.md)
records the prior art, implementation choice and falsifying owner comparison.

## 6 December · preserved storage is not preserved consumer identity

The [LeRobot investigation](experiments/results/lerobot-sharded-2026-12-06/README.md)
reproduces a non-first video-worker failure, incorrect video-path discovery,
file-local timestamp shifts and doubled row offsets. The local amendment passes
1,385 numeric rows and 58 video-bearing rows under the declared controls; seven
native tests pass. PyAV and TorchCodec agree on the corrected and failing video
cases. Fresh constructed confirmation and all failed stages are retained.
This is local software qualification, not policy or physical validation.

The [contribution review](contributions/review-2026-12-06.md) refreshes the ledger
and records merged Retriever #3 plus its tested, open follow-through #23.
No new LeRobot submission is implied. The existing camera-change, owner-value
and Ricci controller gates remain open.

## 4 December · camera fit, scale and the measurement decision

The [camera assessment](engineering/CAMERA_CALIBRATION.md) identifies direct prior
art in calibration acceptance, learned intrinsics, flexible geometric models,
independent comparisons, target fabrication and joint spatial/temporal fitting.
The selected extension is task-specific qualification through the existing engine.
Originality, commercial value and scientific superiority remain unestablished.

[CameraCalibration01](../experiments/camera_calibration01/README.md) retains 13
public images, 12 successful detections, nine configurations, 27 fits and 216
checked validation pose hypotheses. The spline configuration fits training data
best but performs worst on held-out images. Equivalent rational models agree.
All successful models preserve projection under a common 2% scale change;
independent metric references are absent, so every metric verdict is unresolved.
The evidence includes 34 software controls, explicit incompatible/unavailable
environment paths and preflight corrections. No Braude camera or live hardware
is calibrated by this work. Ricci's numerical/controller regression gate remains.

## 4 December · separate optimizer quality from controller qualification

The [numerical comparison](../experiments/ricci_numerics04/RESULTS.md) reconstructs
all 34,916 commands from the 68 retained phase runs. Eight configurations produce
40,608 audited trials on 1,692 captured instances. PIQP 0.8.1 alone passes every
instance. Its native adapter reproduces all audited solutions exactly.

The 68 new native runs reject full substitution: legacy-clock completion is
15/34 versus 14/34, with seven losses and nominal completion falling to 5/8;
sampled-clock completion is 13/34 versus 19/34, with nine losses. Both candidates
remain unpromoted. The public corpus, source comparisons, complete trial streams,
metadata corrections and local raw-store boundaries are retained.

## 3 December · reconcile the complete research and implementation record

The [current-state map](STATE_OF_NISAYON.md) connects native qualification,
measurement tools, predictive sufficiency, model integration, Ricci and the
laboratory. The source update includes the completed November Home/Products/Film
interface and the December instrumentation and predictive modules. The
[publication record](experiments/results/progress-2026-12-03/README.md) separates
fresh checks of the combined source from historical experiments.

The 68 new phase runs retain the 19/34 versus 14/34 completion result and three
regressions; the candidate is rejected. The 25-subsystem register contains 91
primary source records and remains in progress. No physical pilot result,
independent owner-value advantage or competitive superiority is established.

The [live PR metadata snapshot](contributions/status-2026-12-03.json) refreshes all
61 records in the prior ledger. LeRobot #4943 closed without merging on 2 December;
Expo-FT #2 closed without merging on 27 November. Their earlier reproducible
software findings remain, and no closure motive is inferred.

## 27 November · command identity and the laboratory

NV-03 adds strict native completion receipts, shared command declarations for
v3 plans, compatibility with older plans and external review pins. The retained
fabricated-output counterexample makes its trust boundary explicit. Two bounded
CPU cloud executions verified locally; the failed provisioning attempt is retained.
This is execution-adapter evidence, not a production cloud service or total-cost
claim. NL-01 adds local contact protocols and source-bound Ricci inspection.
The later interface release checks Film start, natural end and replay in desktop
Chrome and phone emulation; physical-device acceptance remains separate.

## 24–25 October · native real-data LongWAM qualification

[N100's published packet](https://gist.github.com/manfromnowhere143/d76ce08ce521b36bcf4c15383d71a6f3/67283ffad2d72ccb42b73096b3daac4401646dcb)
retains 16 updates per requested storage arm and seed on two A100 40 GB GPUs.
Baseline and both candidates each succeed 5/5 on each of two declared tasks in
both stages: 60 executions, 20 distinct task/state conditions. Within a seed,
storage arms share FP32 trainable parameters and Adam state; they are dependent.
The stochastic validation loss is not a weight-only comparison. The first
recovered rollout result was rejected for mismatched consumed wrist images;
corrected single-sample rendering and new paired evaluations support the result.
Real-data resume continuity, hardware transfer and owner savings remain open.

## Retained detailed milestones from the prior front page


**3 December — qualify predictions against what actually executes.** The
[gated EDPI extension](EDPI_PREDICTIVE.md) adds exact offline regret bounds
over supplied joint scenarios, with separate admissibility and absolute-loss
limits. A [68-episode native clock experiment](../experiments/ricci_phase03/RESULTS.md)
reproduces all 34 legacy trajectories exactly. Its candidate completes 19/34
cells versus 14/34, but loses three prior completions and is not promoted.
The [current research review](../work/research/edpi-predictive-2026-12-03/RESEARCH.md)
records close prior art, current model interfaces and remaining numerical,
physical-measurement and fresh-confirmation gates. No learned predictive
controller or competitive advantage is established.

**27 November — trace recovery decisions to actual control.** The
[Ricci investigation](../experiments/ricci_brain02/README.md) audits all 202 retained
episodes and executes 34 new native trials. Eight nominal reruns complete;
eleven historical trajectories reproduce exactly in the pinned environment.
The action/time study exposes a task-phase arithmetic boundary. An independent
solver also finds feasible witnesses for all nine terminal QPs in three censored
contact cases, while the original numerical gate correctly rejects their earlier
solutions. These findings narrow the next controller investigation; they do not
establish a recovery gain. A [read-only scientific inspection contract](../experiments/ricci_brain02/OBSERVABILITY.md)
now binds actual observations, decisions, commands, clocks and model identities
for laboratory integration. Candidate promotion and fresh confirmation remain open.

**26 November — physical dependencies, serving contracts and a corrected reader.**
The [Phase II evidence](../experiments/edpi_phase2/README.md) reproduces a
robosuite inertia/fluid mechanism and retains the failed XML identity check that
led to a compiled-model-copy correction. A separate LeRobot serving study runs
324 native software cases: the original validator accepts 20/108 requests,
a generated-placeholder-only proposal 24/108, and a broader optional-visual
proposal 36/108. All match their frozen contracts. No learned policy or physical
task is executed in that serving study.

Challenging those results found a defect in our own reader: it accepted seven
misleading input/type mutations, including a native-rejected NaN state in a
record labeled accepted. The supplement checks all 1,170 assigned input arrays,
refuses those mutations and preserves every original outcome. The original
reader and failures remain reproducible. **167 selected regression tests pass**;
portable readback also agrees outside Git under optimized Python. These checks
support the declared software evidence. Owner acceptance, fresh 32-pair task
confirmation, comparative selection value and complete-cost savings remain open.
[Reproduce the observations and counterexamples](../experiments/edpi_phase2/REPRODUCE.md).

**26 November — reproduced evidence and a limit on active selection.** The
[bounded EDPI study](../experiments/edpi_finite/README.md) reproduces the frozen-policy
cube result: 0/10 unchanged versus 9/10 corrected, with all twenty retained
numerical traces matching the exposed historical conditions. Its new four-case
qualification campaign retains 264 executions across seven methods and three
budgets. The decision-directed selector ties cost-aware static, coverage and
uncertainty selection; no comparative advantage is established. A subsequent
[symmetry proof](../experiments/edpi_finite/SYMMETRY.md) shows why those rules must
agree under this acquisition model. The source, raw observations, independent
model-relative auditor, retained audit defects and reproduction commands are
published together. The [architecture direction](EDPI_RESEARCH.md) keeps
cumulative learning and embodiment research behind their unmet evidence gates.

**24 November — Ricci's first reproducible physical decision experiment.**
The local CPU campaign completed 202 episodes after passing an 8/8 nominal gate.
Baseline and candidate each completed 17/28 held-out cases; the candidate does
not advance. Privileged information rescued one compound-fault case, exposing a
specific action/timing question. All 84 pre-decision comparisons matched; eight
selected success, failure and censored traces passed physics and sensor replay.
The work remains a reference simulation, with contact-solver sensitivity and
protective-terminal behavior unresolved. [Ricci architecture and reproduction](../experiments/ricci_brain01/README.md) ·
[Results and next engineering decision](../work/experiments/ricci-brain-01-2026-11-24/RESULTS.md).

**23 November — preserve valid evidence through reuse and source changes.**
The check executor now preserves the exact bytes of reused observations through
inspection, export, import and continued execution. The unchanged independent
regression went from eight failures and three passes to **11 passes**. A
three-case comparison against competent dependency-aware native checks reaches
the same decisions after the correction. The native comparator was faster in
these exposed scalar cases; no production or complete-cost saving is claimed.
[Failure, controls and comparison](experiments/results/evidence-reuse-2026-11-23/README.md).

A separate **native FSDP qualification** retested a source-ownership correction
against Accelerate's newer loader, including ignored parameters and buffers.
Two real CPU/Gloo ranks passed the candidate's 20 development and eight fresh
confirmation conditions per rank. The base and a late-clear control fail the
owned-source lifetime obligation; borrowed inputs and tensor values stay intact.
The old candidate fails on mixed state, so its earlier evidence cannot simply
transfer. GPU memory, full model preparation and training remain unqualified.
[Source-bound result and offline verifier](experiments/results/fsdp-source-transition-2026-11-23/README.md).

**19 November — LeRobot shutdown correction merged.** The final upstream
Full Tests job executed all four SIGINT/SIGTERM regressions successfully; the
owner-loop correction and tests remain in the audited upstream source. This is
a shutdown result, separate from LongWAM model qualification.
[Contribution audit](contributions/retrospective-2026-11-23.md).

**16 November — review actual evidence and explain recorded reuse.** Read-only
[summary](CHECK_SUMMARY.md), [measurement reassessment](CHECK_MEASUREMENTS.md)
and [dependency explanation](CHECK_EXPLANATION.md) interfaces operate on a
digest-pinned check packet. The reader refuses nonzero JSON numbers that underflow
to zero. A finite differential study checks 64 four-node graphs and 236 SDK
executions against an independently written full calculation. These results do
not establish complete real-world dependencies or a selective-execution advantage.
[Retained qualification](experiments/results/source-refresh-2026-11-16/README.md).

The **23 November source update** passed **2,841 Python tests with 80 explicit skips** and
**622 frontend tests**, strict TypeScript and production build. All 18 public
Mermaid diagrams rendered in light and dark themes. The
[23 November validation record](experiments/results/source-refresh-2026-11-23/README.md)
separates these local checks from historical experiments and unrun hosted CI. The
integrated browser supports the three bounded JSON projections; its older native
ZIP reader has a narrower contract. Later Ricci UI work has its own reference and visual acceptance records; this
Phase II publication does not incorporate uncommitted UI work. Earlier progress remains in the
[dated journal](PROGRESS.md).




## 26 November · Phase II mechanisms and assigned-input verification

The [Phase II packet](../experiments/edpi_phase2/README.md) publishes the physical
fluid/inertia proxy, its failed XML identity control, 324 native serving cases
and seven old-reader counterexamples. The supplement checks all 1,170 assigned
inputs while preserving the original results. Raw observations, frozen sources
and [reproduction commands](../experiments/edpi_phase2/REPRODUCE.md) are retained.
No owner is enrolled; no new selector, fresh task confirmation or complete-cost
advantage is claimed. The prior [finite comparison and symmetry result](../experiments/edpi_finite/README.md) remain negative.


## 23 November · evidence reuse, current-source FSDP and contribution audit

The [byte-preserving reuse correction](experiments/results/evidence-reuse-2026-11-23/README.md)
repairs review/export after valid native observations are reused. Eleven independent
controls pass; the matched dependency-aware native comparator is faster on these
exposed scalar cases. The [FSDP source-transition proof](experiments/results/fsdp-source-transition-2026-11-23/README.md)
uses actual CPU/Gloo loading with current ignored-parameter/buffer paths and
keeps full preparation/GPU gates open. The [historical retrospective](contributions/retrospective-2026-11-23.md)
reconciles 58 attributable PR records, including LeRobot #5295's final executed
regressions and retained merge. These are distinct evidence scopes.

This preserves the previously reviewed public progress entries. Dated statements
retain their original scope. Private operational followups remain outside the
public source history. See [current capabilities](CAPABILITIES.md) and the
[README](../README.md) for current interfaces.

## Progress through 9 November 2026

**9 November — declared dependencies, partial work and portable continuation.**
New plans stay unresolved when the bounded Python witness observes an unbound
external read. The calibration example declares a prospective digest, permitted
use and export permission; handlers consume captured bytes. Partial execution
can retain independent observations while missing inputs withhold affected
checks. Review now reconstructs completed receipts inside unfinished runs.
Pinned import reconnects a portable packet to a new execution with current
inputs and mandatory fresh confirmation.

The complete qualification suite passed 974 tests with zero skips before this
source refresh. Three exposed calibration continuations distinguish valid
reuse, stale-pin refusal and a freshly tested rejected candidate. These controls
do not establish complete dependency discovery, owner savings or deployment
acceptance. [Inspect the implementation, controls and limits](experiments/results/main-refresh-2026-11-09/README.md).

**9 November — the instrument source joins the public tree.** The browser
application, data-export code, contracts, tests and retained display fixtures
are now alongside the engine. Mobile controls, offline setup recovery and local
portable review have retained qualification. Cinematic imagery communicates a
future vision; recorded evidence remains separately identified. Source publication
and website deployment have distinct receipts.
[Run the instrument](../apps/instrument/README.md) · [Current interface status](ui/README.md).

**9 November — research narrows the next build.** RoboArchitect, PyRUA-REAL,
AdaptiTest and current robotic evaluation infrastructure overlap generic
improvement loops, memory and simulation orchestration. The useful open question
is whether scoped qualification under change improves defensible decisions and
complete work against an equally capable native workflow. The staged-input
controls matched native decisions without showing a work reduction; the earlier
calibration cost comparison remains stopped on measurement defects. No learned
selector, new backend or owner trial is implied.
[Read the source-pinned assessment](FRONTIER_REVIEW_2026-11-09.md).

**Completed investigations stay closed.** The five-pair LongWAM task subset had
success in every condition for both deployments and no observed improvement.
The inference screen missed its frozen target. The rank-recovery campaign
completed its declared software scope and retained the omitted-CUDA-state
failure. These results do not create a new GPU allocation or a pending rerun.
[Current reconciliation](experiments/results/main-refresh-2026-11-09/README.md#research-and-closed-campaigns).

**1–9 November — reference uncertainty, cost feasibility and dispatch.**
[Reference sensitivity](REFERENCE_SENSITIVITY.md) widens a finite audit under
supplied bounds on wrong labels; it does not establish reference truth.
[Cost opportunity](COST_TARGET.md#screen-the-opportunity-before-building--1-november-2026)
can rule out an optimistic savings target when too little work is removable.
The [investigation worker](ENGAGEMENT_INVESTIGATIONS.md) now checks selected
inputs and live thread evidence before dispatch and preserves existing jobs on
discovery-only changes. Its structure and exact-citation checks remain separate
from semantic correctness.

The dated findings below retain their original source and measurement scope.
They are not all new validations of the current checkout.

**1 November — actual pi0.5 identity checks, with an unresolved parity result.**
Four Linux/A100 starts and three full-checkpoint hashes completed. Both deliberately
wrong identities were refused. The candidate added about 35.20 seconds to the
specified startup endpoint in one ABBA block. All four action arrays differed,
including repeated unchanged-base starts; the frozen exact-parity criterion
failed. [The GPU addendum](https://gist.github.com/manfromnowhere143/45eb127aa8f4b776e10374c7dfef7781#file-gpu_check-md)
retains the limits. This supports bounded backend checks, not unchanged robot
behavior, owner savings or candidate adoption.

**1 November — evidence-bound upstream investigation.** A manually invoked
worker now produces a bounded, cited proposal from a retained thread and selected
records. Repeat invocation of the same job does not call the model again.
[Its controls and measured pilot](ENGAGEMENT_INVESTIGATIONS.md) retain the
failed canary and substantial context cost. Autonomous delivery and improved
future investigation quality remain unestablished.

**29 October — Long-WAM was merged upstream.** The author integrated the
[LeRobot port](https://github.com/huggingface/lerobot/pull/5008), including the
shared-weight loading and saved-processor corrections from this investigation.
Merge is an upstream engineering outcome; matched checkpoint benefit and
complete owner savings still require their own evidence.

**28 October — missing measurements preserve uncertainty.** The
[monitoring audit review](experiments/results/monitoring-audit-review-2026-10-28/README.md)
checks partial labels, undefined conditional rates and valid successes against
an enumeration oracle. Its finite constructed controls support conservative
bounds in scope; they do not establish correct real-world reference labels.

**28 October — native capture cost reduced.** The
[capture comparison](experiments/results/native-capture-cost-2026-10-28/README.md)
found 18–19% lower median full-process time against the previous Nisayon recorder
on two exposed camera conditions. All six pairs were faster, recorded bytes
matched, and both median-memory gates passed. The faster persistent-buffer
candidate failed its memory gate and remains rejected. Both diagnostic
controllers still failed their task. These are recorder improvements, not
complete owner-workflow savings.



**25 October — evidence applicability now has an explicit dependency model.**
The current-source SDK planner explains which checks code, data, runtime, scoring
and population changes require. One reviewed model matches a competent native
workflow on six exposed normalization decisions, including three unsuitable
controls; the unchanged procedure repeats the result on new confirmation
vectors. Native Python is faster in both runs. [The result, costs and replayable
records](experiments/results/evidence-applicability-2026-10-25/README.md)
support scoped correctness. Independent untouched reuse, owner effort savings
and the twofold complete-cost target remain unproven.

**25 October — the SDK has a complete first-use path.** The 0.2.0 developer
preview packages a runnable example, Python and CLI workflows, and portable
review outside the original environment. Assessment now verifies the exact
record bytes it decodes; controlled post-scan changes that previously created
false acceptance or erased cost now invalidate the result. The
[SDK and interface audit](SDK_REVIEW_2026-10-25.md) also identifies the
viewer schema mismatch and compares the next research direction with current
primary sources. [Start with the exposed example](QUICKSTART.md).
External adoption, browser visual acceptance, robot deployment acceptance and
the twofold complete-cost advantage remain unestablished.

**24 October — full-weight checkpoint continuation qualified.** Published
LongWAM IDM weights complete two optimizer updates and an exact fresh-process
continuation on each of two synthetic seeds. All 25 declared gates pass;
next-update witnesses match on both ranks of the two-A100 run. The
[result and continuation diagram](experiments/results/native-continuation-2026-10-24/README.md)
link the combined candidate, retained failures and published reproduction packet.
This qualifies the instrumented LeRobot/Accelerate recipe. Training quality,
owner adoption, changed-topology recovery and complete-cost savings remain open.

**24 October — changed data can invalidate unchanged code.** A controlled check
with OpenPI's native statistics loader exposed an omitted-input limit: the old
SDK still reported prior evidence applicable after an undeclared statistics
file changed, while fresh execution rejected the changed result. New plans
require a bounded witness of owner-file read attempts. Undeclared reads prevent
acceptance; explicitly declared data changes invalidate reuse. Initial and fresh
inputs confirm both controls. [Inspect the experiment, migration and limits](experiments/results/owner-read-witness-2026-10-24/README.md).
This strengthens a software evidence boundary; dependency completeness, owner
value and the twofold complete-cost target remain open.

**24 October — two image fixes qualified together.** The exact OpenPI #1016
and #1050 patches pass all 48 declared CPU image checks and both native helper
tests on initial and fresh inputs. A deliberately incorrect reshape passes the
shape/finiteness screen but fails pixel-identity checks. The original authors'
fixes, all failures and setup costs are retained in the
[composition result and runnable example](experiments/results/openpi-image-composition-2026-10-24/README.md).
This establishes the checked image contract; owner acceptance, task quality and
complete-cost savings remain open.

**24 October — owner-effort measurement is ready.** A local recording example now
keeps active setup and review time separate from agent runtime, retains
interruptions, and includes engineering rates, preparation and explicit charges
in the finite cost comparison. Owner acceptance remains a separate requirement.
[Run the recorder and inspect its checks](../examples/qualification/owner_effort/README.md).
No owner comparison has started; measured savings and competitive superiority
remain unestablished. The [prospective protocol](OWNER_COMPARISON.md) now
addresses review carryover, incomplete assignments and full preparation costs.

**24 October — a frozen contract reused without adaptation.** The same executable
CPU mixing contract bound to the exact base and head of Kornia PR #5958. Native
Python and Nisayon rejected both unsuitable revisions and a precision-damaging
control, while accepting the previously qualified correction. The selected
proposal's new generator feature remains outside scope; its title and body had
appeared in prior selector discovery. [Read the result, selection boundary and
reproduction](experiments/results/contract-reuse-2026-10-24/README.md).
Fresh confirmation matched all four decisions with zero false acceptance among
three unsuitable sources; all 24 role outputs reproduced in unchanged replay.
Binding plus workflow took 32.67 seconds with native Python and 57.04 seconds
with Nisayon across four candidates. The twofold complete-cost target remains
unproven. The reusable package benefits both workflows; owner effort saved has
not been measured.

**23 October — untouched software reuse, matched quality.** A fresh selector chose
[Kornia PR #6277](https://github.com/kornia/kornia/pull/6277) outside the recorded
exposure inventory. The unchanged SDK and a capable native-tools-plus-agent
baseline each made all five candidate decisions correctly, with zero false
acceptances among four unsuitable variants. The accepted correction passed
32/32 reserved native conditions; both frozen workflows reproduced.
[Inspect the comparison, costs and portable evidence](experiments/results/untouched-reuse-2026-10-23/README.md).
Nisayon took 651.9 versus 634.8 seconds of solver time and used 24.4% fewer counted
tokens. Complete economic cost remains unknown and the twofold target unproven.
This is one CPU software incident with a publicly known remedy; it establishes
neither independent human replication nor owner or robot acceptance.

**23 October — current GR00T patch qualification.** Nisayon qualified the author's
[PR #796](https://github.com/NVIDIA/Isaac-GR00T/pull/796) against real dataset
statistics and normalization: 18 development and 32 fresh generated cases pass;
42 upstream tests pass with 12 missing-data skips. The SDK rejects the original
defect and a plausible wrong fix, and portable review preserves the scoped
verdict. [Inspect the evidence and reproduce](experiments/results/groot-statistics-2026-10-23/README.md).
This supports the stated NaN correction on CPU. Owner adoption, robot outcomes
and the twofold complete-cost target remain unestablished. The separate Kornia
case above tests reuse of its frozen procedure.

**23 October — native SDK, portable review and the cost target.** The Python
SDK and `nisayon-qualify` bind an owner project and environment, retain native
reference/control/candidate calls, and assess a declared software relation.
Portable bundles can be reviewed without executing owner code. Start with the
[native example](NATIVE_QUALIFICATION.md) and [review guide](PORTABLE_REVIEW.md).

The [native cost comparison](experiments/results/native-sdk-2026-10-23/README.md)
matched all 21 expected decisions in each arm. The planner chose the same probe
as the fixed baseline; measured workflow time was 196.6 versus 193.3 seconds.
This does not establish the twofold complete-cost target. Fresh confirmation
caught a defect that diagnosis alone would have accepted. Complete economic
cost remains unresolved. The [next owner experiment](OWNER_COMPARISON.md)
tests avoidable setup, adaptation and review, followed by untouched reuse;
its required owner records remain outstanding.

22 October: the separate native checkpoint investigation produced two public
LeRobot corrections: [completed accumulation windows](https://github.com/huggingface/lerobot/pull/5061)
and [interrupted checkpoint publication and EMA recovery](https://github.com/huggingface/lerobot/pull/5062).
Their finite CPU evidence and failed checks are described in the submissions.
At the date of that entry, the accumulation change remained a draft pending native distributed qualification;
maintainer adoption and full-weight training quality are not established.

20 October: an [evidence-transfer review](experiments/results/evidence-transfer-2026-10-20/README.md)
examines whether another verifier improves a deployment decision. A check of
published aggregates separates lower conditional error from reduced coverage;
hypothetical cost changes can reverse the preferred choice. The proposed
expansion is reuse of qualified experimental procedures, with applicability,
fresh task confirmation and complete owner effort still to be established.

20 October: a [RLE-Bench summary review](contributions/rlebench-phase-review/README.md)
finds that an embedded step reward can be paired with another phase's metadata.
A two-line reorder on the existing contributor's draft keeps the selected reward,
success rate and gate result together. All 16 selected native tests pass, and
12 constructed CLI cases agree; the eight new regressions fail on the unchanged
draft. The source, failures and an incomplete-fix control are retained. Adoption,
executed robot trials and owner savings remain unproved.

20 October: an [ASPIRE validation review](contributions/aspire-validation-review/README.md)
reproduces a normal CLI reporting success after its child fails without producing
a new outcome. The proposed correction isolates each attempt's retained records,
including late completions, while preserving valid evidence after simulator
teardown exits. All 56 selected checks pass, or 65 when combined with the
existing contributor's separate metadata patch. These are controlled software
results; adoption, physical confirmation and owner savings remain unproved.

19 October: an [evaluation resume review](contributions/emerge-resume-review/README.md)
reproduces a mixed-budget campaign in three EMERGE-Policy evaluator entrypoints.
The proposed patch binds effective action limits, settling steps, episode
timeouts and feedback allowances. All 30 selected controls pass; the original
failures and an incomplete default-handling correction are retained. Task
execution is controlled, with no inference or robot-outcome claim.

19 October: a [G1 simulation reset review](contributions/g1-reset-review/README.md)
reproduces swallowed policy-reset errors and proposes handling viewer input on
the control thread. Sixteen selected checks pass with the patch, including an
actual recurrent-policy reset comparison. The upstream failures and an incomplete
fix are retained. This is a proposed software correction; locomotion improvement
and owner savings are unmeasured.

19 October: the invited [LongWAM port review](contributions/longwam-cuda-qualification/README.md)
now includes full-weight IDM and COD execution. Fourteen original/candidate
case bodies pass after CPU loading and CUDA transfer on an A100 40 GB; the
fourteen direct-loading setup errors are retained separately. Exact fixtures,
a proposed changed-observation reset check, model identities and an offline
report reader make the result inspectable. These are software checks with
synthetic inputs, not physical task confirmation or measured owner savings.

The public source includes validated engine and instrument source through
9 November 2026, alongside the selected native contribution packets. Each packet records its source, qualification and review status. The
[release notes](RELEASE.md) identify earlier source snapshots.

The latest research sharpens the question: which experiment could change the
correction we choose? Full cause identification can demand observations that
add nothing to that choice. This distinction is now executable in a small
offline module. Its cost is still tied by a competent conventional calculation.

Confirmation also has to earn its cost. An exact constructed study now qualifies
randomized prediction audits against ordinary sequential and binomial tests.
With a perfect predictor available before execution, the stronger comparison
uses 22.105 expected fresh acquisitions versus 26.840 at slightly higher support
probability. Extra contexts, prediction and preparation must fit inside the
remaining 4.735 execution cost units. This conditional result has no qualified
owner predictor, robot saving or production acceptance rule.

| Work | Retained result | What remains open |
|---|---|---|
| [System and frontier review, N038](experiments/results/n038-system-review-2026-10-15/README.md) | Reconciled the implementation, evidence and alternatives; qualified Arisole 0.1.5 identity inference with a local correction. | Software qualification does not establish owner value. |
| [Distinguishing experiments, N039](experiments/results/identifiability-001/README.md) | Three constructed families preserve ambiguity until a selected observation distinguishes six possible mechanisms. Twenty controls pass. | Competent conventional selection ties at six observations; reuse is untested. |
| Owner recruitment, N040 | Two researched invitations sent and verified, alongside the existing Orin request. | Participation and deployment records remain missing. |
| [Current research and proxy readback, N041](experiments/results/n041-decision-value-2026-10-15/README.md) | Nine selected primary papers, including revisions through 14 October; reproduced CureWM's published scalar analysis with 20 native checks and 11 separate controls. | Proxy discrimination and autonomous loops do not establish Nisayon's correction or economic advantage. |
| [Decision probes, N042](experiments/results/decision-probes-001/README.md) | Separates declared correction choices while preserving possible causes; 25 new and 20 existing controls pass. | Caller-supplied decision equivalence, fresh confirmation, complete effort and separate reuse still need qualification in an owner case. |
| [Async client identity, N044](experiments/results/native-routing-001/README.md) | Reproduced a collision between distinct clients in vla.cpp PR #34. Minimal length framing changes native transport controls from 3/5 to 5/5; six unchanged queue tests pass. | Report and correction sent upstream. Adoption, a connection to an owner's deployed failure, and comparative savings remain unproved. |
| [Prediction audits and complete cost, N045](experiments/results/prediction-audit-001/README.md) | Four primary papers; exact finite qualification with misleading-prediction controls and a stronger native stopping comparison. Validity survives bad predictions in scope; cost and power can worsen. | Fresh acquisitions can be saved only with suitable pre-execution inputs and sampling. Existing finite confirmation obligations remain unchanged; owner value and reuse are untested. |

The [decision-probe example](../scripts/experiments/probe_decisions.py) has four
constructed hypotheses and two declared choices. One probe, with declared cost
one, determines the choice while leaving two causes possible. Full identification
costs four using two probes. The competent conventional decision calculation
also costs one. These are declared observation units, not measured engineering
effort or a fourfold competitive gain. A shared label must cover both the
correction and its confirmation requirements. The tool checks label coverage;
it cannot establish that the equivalence is physically justified.

The CureWM readback covers 12 suite/arm cells and 3,990 matched action conditions
per arm. Goal AUROC improves from 0.4955 to 0.7429. On LIBERO-10, AUROC is 0.4930;
at the published diagnostic threshold, low optimism on failed conditions coexists
with rejection of 329/331 successful conditions. The authors already report this
limitation. This is a check of exposed scalar records, with no new policy or
simulator execution. A cheap proxy needs decision-specific qualification and
cannot replace fresh task confirmation.
