# Nisayon

**Qualification under change for physical AI.**

A robot policy can fail after a calibration update, a delayed observation or a
reset, even when its learned weights are unchanged. A correction must address
the failure, preserve task progress and survive fresh confirmation.

Nisayon is an experiment engine for that work. Given a working deployment, a
changed deployment and a failed task, it binds the relevant source and inputs,
executes bounded experiments, tests a frozen correction on fresh conditions and
retains the regression. When the evidence cannot support a decision, the result
stays unresolved.

**[Python SDK and CLI](docs/QUICKSTART.md) · 0.3.0rc11 from source · 15 December 2026**

Run `uv run --frozen nisayon study lift` from this checkout with Python 3.12.
The command scores 240 recorded height traces. The candidate clears the
final threshold on 109 resets but reaches the early threshold on only 101.
The requirement was 102. **Reject the change.**

[Explore the installed interfaces](docs/CAPABILITIES.md) with
`nisayon discover`. Try `nisayon study hold` for an unresolved measurement
or `nisayon study ricci` for the controller comparison. The [three studies](docs/reviews/sdk-catalog-2026-12-15/README.md)
run offline after installation. The hosted v0.2.0 prerelease predates them.

[Follow Ricci through a missed command](#how-early-did-ricci-have-to-act) ·
[Check the fallback deadline](#was-the-fallback-ready) ·
[Follow the encoder sample](#can-the-receiver-work-while-the-driver-waits) ·
[Time the next sample](#when-can-the-next-command-arrive) ·
[See the 120 paired resets](#when-eight-resets-agree) ·
[Compare the stopping rules](#how-many-pairs-are-enough) ·
[Reproduce the results](#reproduce) ·
[Inspect the next decision](#what-would-justify-the-next-experiment)

![Seven investigations, including two simulated tray recoveries with full PIQP and the unresolved comparison with OSQP.](docs/reviews/progress-2026-12-15/evidence.svg)

[Evidence behind the map](docs/reviews/progress-2026-12-15/README.md) ·
[All workstreams and open questions](docs/STATE_OF_NISAYON.md)

## What must we check again after each change?

In a [G1 tray task](#what-happens-after-the-tray-is-down), I tested whether
a change that improved lift also left the hands ready for the next operation.
Fresh confirmation stopped with the tray still attached. That led to a
[second question](#what-survives-a-missed-command). When the robot
cannot issue a command in time, which observations should it keep?
Following one command [through the receiver](#when-can-the-robot-try-again)
exposed a second deadline. The sender must also be free to try again.

I followed the command in two directions. At the controller,
a [second solve](#did-a-second-solve-save-the-task) recovered twelve
commands without saving another service. At the [simulated joints](#what-reached-the-joints),
the same loss of drive produced different outcomes depending on when
it occurred inside a single command. I can now ask [which reading
would settle the decision](#which-reading-would-settle-it) and how
accurately it must be timed.

In [Lift](#when-eight-resets-agree), eight sampled resets gave the same
answers before and after a small change. Reusing the rest of the archive
would have approved a policy that lost seven early lifts. I then asked
[how much fresh evidence would be enough](#how-many-pairs-are-enough).
At 300 independent pairs, doubling disagreement from 6% to 12% cut the
fixed rule's acceptance of good simulated changes from 84.69% to 45.81%.
At 12%, [even the upper bound](#could-a-different-stopping-rule-rescue-300-pairs)
fell short of the 80% requirement.

I also tested a deliberate hold. [Can one setting reduce updates across
every lift?](#can-one-setting-work-on-every-reset) Three simulated resets
show how separate pairs can pass even when no common setting works.

In a [MuJoCo experiment](#when-the-reference-moves), three successive
proposals brought a slider closer to its target. Only the first two stayed
within the original speed allowance. A reviewer can
[recompute the decisions](#review-the-controller-sequence) from the recorded
steps without running the controller.

Nisayon tracks declared dependencies, reruns affected checks and preserves
applicable observations. Reusing a measurement, recomputing its score and
accepting a changed system each require different evidence.

The longer-term research aim is **physical intelligence that acquires and retains
competence without weakening the evidence required to accept a change**. The
[EDPI research direction](docs/EDPI_RESEARCH.md) connects evidence applicability,
experimental economy, cumulative adaptation and the physical consequences of
uncertainty. Each step has its own proof obligation. Whether stronger
qualification improves learning remains an open question.

Three execution paths answer different questions.

| Path | What runs | What the result can establish |
| --- | --- | --- |
| Closed-loop task experiments | CPU Lift, a guided slider and a G1 tray task with changed contact and control | Task outcomes on assigned conditions, accepted changes, and the last observed state under each contract |
| Native software qualification | Source-bound reference, control and candidate functions; captured calls and owner-file reads | The declared software obligation in the recorded environment |
| Declared dependency checks | Input acquisition, check selection, partial reuse, scoring and required confirmation | Applicability and a scoped decision under an explicitly reviewed dependency model |

Temporal tests exercise action chunks, late responses, clock uncertainty and
reset state. Native episode capture records LIBERO/LeRobot transitions, terminal
observations and physics/success calls for replay. Finite offline probes select
observations that distinguish declared causes or correction choices. These tools
have separate entry points and acceptance rules; the implementation map below
shows their boundaries.

The browser instrument combines retained replay, bounded local contact protocols
and read-only scientific inspection. Recorded observations, newly computed local
results and authored imagery remain distinguishable. **Ricci has separate exhibit and physical
research paths within Nisayon.** Its authored Motion Study remains a design
artifact. The [Ricci Brain 01 experiment](experiments/ricci_brain01/README.md)
now tests contact/load decisions in a pinned G1 reference simulation, with a
separate evidence adapter. Neither path establishes Ricci dynamics, validated
hardware or a live control connection. Source publication and website deployment
are separate releases.

The [Ricci Brain research API](experiments/ricci_research/README.md)
lets a researcher supply observations, restore a G1 simulation and
change one decision. On a simulated tray task, six of fifteen pairs
of timely calls led to setdown when every job could start. Only three
pairs worked when a [busy worker](experiments/ricci_research/README.md#can-the-worker-start)
had to skip the next call. The [replay comparison](experiments/ricci_research/BRANCH.md)
checks each continuation against a new run from reset.

The [service reader](experiments/ricci_service/README.md#inspect-an-interval)
follows a recorded choice through the next simulated drive and sensor
reading. It keeps the historical command beside a separate check of
what the receiver could use by its deadline.

The [measured Ricci follow-up](experiments/ricci_timing/README.md)
runs the controller and simulator concurrently through withdrawal and
inspection. A command can be usable while the worker is still busy.
On one sensor seed, withholding a late reply and skipping the following
update together reproduced a stop more than 300 releases later.
Each change alone let the task finish. All 39 timed simulations replayed
under their recorded schedules. No dispatch rule improved completion.

The [next comparison](experiments/ricci_boundary/README.md)
found a specific recovery. With the worker busy for over 41 ms,
one pending observation let the simulated robot finish twice where
immediate dispatch stopped. The queue gave no general advantage.
A [separate experiment](experiments/ricci_boundary/CARRY.md)
isolated a later interruption that depended on which state the
worker retained from two discarded replies.

A late command can still influence the next one. I [tested whether to
keep its solution](#should-ricci-reuse-a-late-solution) on ten new G1 resets.
Restoring the earlier solution finished eight tray services. Keeping the
new one with receiver feedback finished nine. The original controller
remains in place.

[Two schedules](#why-did-the-call-take-32-milliseconds) then eliminated
missed starts. Neither finished more tasks. The interruptions led to
one specific constraint at the right ankle. Retrying just the
rejected commands left the completion count unchanged.

Using the second solver, PIQP, throughout the task exposed two falls.
Delaying a single reply reproduced each one. In both runs the left foot
lost reliable support just as the robot shifted its weight onto it.
[Lowering its target by 2 mm](#how-early-did-ricci-have-to-act)
let the robot finish. The [nine measured attempts](experiments/ricci_warning/README.md)
show when that correction reached the joints and why the comparison
with the original controller remains open.

The intended advantage is the same defensible engineering decision with less
complete work. Setup, failed attempts, rechecks, confirmation and review all
count. A [writer session](#what-the-experiments-found) cut the cost of
rechecking a simulated campaign. **The complete advantage over a competent
workflow remains open.** The next proof needs an independently owned
consequential change, followed by an untouched case using the frozen procedure.

[Run the reviewer proof](docs/REVIEWER.md) · [SDK walkthrough](docs/QUICKSTART.md) ·
[Available capabilities](docs/CAPABILITIES.md) ·
[Research direction](docs/EDPI_RESEARCH.md) ·
[Predictive evidence](docs/EDPI_PREDICTIVE.md) ·
[Camera calibration](docs/engineering/CAMERA_CALIBRATION.md) ·
[Controller numerics](experiments/ricci_numerics04/README.md) ·
[Open the instrument](https://nisayon.danielwahnich.dev/)

[Current state across the workstreams](docs/STATE_OF_NISAYON.md) ·
[System map](#the-system-and-the-next-proof) · [Successive changes](#when-the-reference-moves) · [Results](#what-the-experiments-found) ·
[Code and review](#inspect-the-work) ·
[Latest progress](#latest-progress) ·
[Contributions](#external-corrections-and-open-decisions) · [Current boundary](#current-evidence-boundary) ·
[Run it](#reproduce) ·
[Experiment records](docs/experiments/README.md) · [Release](docs/RELEASE.md) ·
[Apache-2.0](LICENSE)

## The system and the next proof

The implemented tools bind source and assets, execute bounded experiments,
preserve incomplete attempts, check evidence, and confirm frozen corrections.
Deployment-specific software investigations also run against native upstream
implementations. These are concrete components and experiments; a general
intervention compiler, adaptive selector and reusable deployment product remain
proposed. A separate [finite active qualification study](experiments/edpi_finite/README.md)
now executes a bounded selector and audits its results through the existing SDK;
it is research code, with no demonstrated acquisition advantage. The subsequent
[Phase II probes](experiments/edpi_phase2/README.md) establish measurable physical
and serving-contract differences and strengthen assigned-input verification.
They stop before a new selector because owner-defined correction validity and
complete-cost headroom are still missing.

```mermaid
flowchart TB
    accTitle: From a proposed change to a scoped decision
    accDescr: The engineer supplies the change and the acceptance rule. Closed-loop tasks, native software and declared checks retain separate evidence. Task readers protect the original requirement while tracking the accepted parent. G1 review also distinguishes controller memory, applied actions and the last observed state. Software review and declared continuation have their own limits.
    O["Engineer defines the task<br/>and acceptance rule"]:::contract
    O --> L["Closed-loop tasks<br/>Lift · slider · G1 service"]:::execution
    O --> N["Native software<br/>reference and controls"]:::execution
    O --> Q["Declared checks<br/>select · acquire or reuse"]:::execution
    L --> LT["Sensors · applied torque<br/>resets · attempts · costs"]:::record
    N --> NT["Source and inputs<br/>calls · outputs"]:::record
    Q --> QT["Dependencies and receipts<br/>inspection · confirmation"]:::record
    LT --> V["Each reader checks its own<br/>evidence and requirements"]:::contract
    NT --> V
    QT --> V
    V --> A["Task decision<br/>Check protected goals<br/>and required follow-up"]:::execution
    V --> S["Software decision<br/>Review the candidate<br/>Deployment remains open"]:::execution
    V --> P["Continue declared checks<br/>Bind current inputs<br/>Confirm on fresh evidence"]:::execution
    classDef contract fill:#e8f1f8,stroke:#496985,color:#13283b,stroke-width:1.5px
    classDef execution fill:#14364b,stroke:#168aad,color:#ffffff,stroke-width:1.5px
    classDef record fill:#eef5f4,stroke:#2c7a7b,color:#123b3c,stroke-width:1.5px
```

A software verdict covers the declared software behavior. The
[slider campaign](docs/ARCHITECTURE.md#a-persistent-requirement-across-changes)
uses its own task rules to decide which controller advances. The
[implementation map](docs/ARCHITECTURE.md#implemented-code-and-data-flow)
and [native qualification flow](docs/NATIVE_QUALIFICATION.md#python-interface)
identify the entry points.

The [inspection example](examples/qualification/sequential_audit/README.md)
uses declared checks. [Captured measurements](docs/engineering/PHYSICAL_INTERFACES.md)
can supply inputs when their validity conditions hold. The serving study
reconstructs its assigned inputs using a protocol-specific reader. The
[camera comparison](experiments/camera_calibration01/README.md) retains image
fits and pose hypotheses with metric qualification unresolved. I used
those fits to ask [whether one offset can explain every reading](#can-one-offset-explain-every-reading). The
[predictive analysis](docs/EDPI_PREDICTIVE.md) bounds loss and regret on
supplied scenarios. Its integration with a predictor remains proposed.
The browser exposes selected records for inspection. Native episode capture,
scripted timing tests and upstream training studies keep their own execution
and evidence requirements.

The next milestone is one engineer's live choice between a runtime correction,
more training or data, and a different policy. Start with that engineer's
existing stack and competent conventional tools. Freeze the outcome and sampling
rules, confirm the selected correction on fresh task conditions, and measure
setup, failed attempts, diagnosis, confirmation, adoption, review and maintenance.
Equal or lower conventional cost at matched quality rejects the value claim
on that case. A separate untouched incident must then establish repeat use.

The current owner gate remains open: no participating owner case is admitted
for the prospective matched comparison. Existing interest and upstream adoption
are distinct from enrollment, permitted evidence and a live decision. Initial
intake has a four-engineering-hour ceiling. The
[owner protocol](docs/OWNER_COMPARISON.md) and
[9 November research assessment](docs/FRONTIER_REVIEW_2026-11-09.md) specify the
competent baseline, complete costs and conditions that would reject expansion.

## What survives a change

Reuse is a claim about a particular observation and its dependencies. The
engine binds current inputs before execution and verifies the exact bytes it
later reviews. A changed calibration invalidates its dependent observations;
an unrelated change can preserve them. A scoring-only change can reuse an
applicable observation while requiring a new score. Missing dependencies withhold
affected work. Required confirmation still runs.

The [second-upgrade example](examples/qualification/compound_change/README.md)
makes composition explicit. A faster conveyor and a longer exposure each pass
an illustrative travel limit; together they fail. The existing engine reruns
the affected combined check and its confirmation. Only the fixed reference is
reused. Across six authored cases it matches the competent dependency baseline
on all 24 decisions and check plans; no observation or complete-cost advantage
is established.

```mermaid
flowchart TB
    accTitle: Evidence after two separately accepted changes
    accDescr: Original observations support the individually changed configurations A and B. Their accepted verdicts do not establish acceptance of AB. The current combined configuration and known history enter the existing dependency check. Applicable fixed evidence can be reused, affected measurements and confirmation run again, and the reviewer returns a scoped decision or unresolved.
    O["Original qualification"] --> A["A observations<br/>separate acceptance"]
    O --> B["B observations<br/>separate acceptance"]
    A -. "verdict is not transferable" .-> AB["Current A+B<br/>configuration + history"]
    B -. "verdict is not transferable" .-> AB
    AB --> C["Existing composite check<br/>reuse applicable reference<br/>acquire affected observations"]
    C --> F["Required fresh confirmation"]
    F --> R["Scoped support · reject · unresolved"]
```

An [executable finite proof](docs/experiments/results/compound-decision-proof-2026-12-13/README.md)
also preserves opposing models under shared measurement error and refuses an
empty feasible set. Even agreement on a model leaves acceptance unresolved
when a mandatory measured interval crosses the limit. These are exact controls
over supplied states; physical coverage remains a separate obligation.

```mermaid
sequenceDiagram
    accTitle: Evidence applicability across a change and a restart
    accDescr: The owner supplies current inputs and a reviewed dependency model. The executor checks prior receipts and bytes. Applicable observations may be reused; changed dependencies require acquisition and unknown dependencies withhold affected checks. Scoring follows its own dependencies. Required confirmation runs before a scoped review. Portable import cannot bypass this sequence.
    actor Owner
    participant Run as Executor
    participant Prior as Prior records
    participant Native as Native handlers
    participant Review as Reviewer
    Owner->>Run: Bind current inputs<br/>model + frozen rule
    Run->>Prior: Check identities<br/>receipts + bytes
    alt Applicable observation
        Prior-->>Run: Exact producer bytes
    else Relevant dependency changed
        Run->>Native: Acquire observation
        Native-->>Run: Result + record
    else Required dependency unknown
        Run-->>Owner: Withhold affected work<br/>decision unresolved
    end
    Note over Run,Native: Independent eligible work<br/>can continue.
    Run->>Native: Execute eligible<br/>scoring rechecks
    opt Confirmation inputs available
        Run->>Native: Execute required<br/>fresh confirmation
        Native-->>Run: Retain attempt + cost
    end
    Note over Run,Review: Missing required confirmation<br/>leaves the decision unresolved.
    Run->>Review: Bound records<br/>actual execution status
    Review-->>Owner: Scoped decision + reasons<br/>remaining obligations
```

The owner supplies dependency completeness and trusted handlers. Digests establish
byte identity, not physical truth. A coherent output for an unassigned input can
still fail the promised experiment. The [serving-reader correction](experiments/edpi_phase2/README.md#failures-remain-part-of-the-result)
checks that separate premise without changing the qualification kernel. Actions that change a trajectory require fresh
closed-loop execution; observations from the old future cannot answer that
counterfactual. The [applicability contract](docs/EVIDENCE_APPLICABILITY.md),
[executor](src/nisayon/qualification/checks.py),
[portable continuation](docs/PORTABLE_REVIEW.md) and
[dependency explanation](docs/CHECK_EXPLANATION.md) expose these rules.

On 23 November, an independent regression found that reused JSON was decoded
and serialized again, changing its bytes and breaking later review and export.
The [narrow correction](docs/experiments/results/evidence-reuse-2026-11-23/README.md)
preserves already verified producer bytes. All eight failing reuse cases now
pass; calibration invalidation, tamper reacquisition and unknown-input refusal
remain effective. This repaired continuation and reviewability. It did not
demonstrate a false task acceptance or a cost saving.

## What happens after the tray is down

I changed the simulated sole friction and controller of a G1 carrying a
tray. Setting friction to 0.35 alone worked on both development resets.
Installing the revised controller alone also worked. Together they produced
two falls. At 0.50 the combined change gained 9.92 and 9.80 mm of sustained lift.
The robot put the tray down, withdrew both hands and returned to an
inspection height in the same simulation. A controller change on the
original soles also worked in development.

```mermaid
flowchart TB
    accTitle: The last development change and the last observed G1 state
    accDescr: The original pair and the 70 millimetre change pass development. A larger lift is rejected. The accepted 70 millimetre change completes one reserved condition. The supervisor ends the other at 6.66 seconds before the tray is released. Confirmation remains unresolved. Two diagnostic retries failed timing or convergence checks. Selective retries completed the fixed comparison but did not qualify on measured timing.
    R["Original task and two<br/>development resets"]:::contract --> J["New contact and controller<br/>70 mm lift command"]:::execution
    J --> B["80 mm command<br/>One fall · rejected"]:::gate
    B --> H["Keep the 70 mm pair<br/>Check two reserved resets"]:::record
    H --> P["180 g · set down the tray<br/>Park and inspect"]:::record
    H --> U["220 g · stopped at 6.66 s<br/>Tray still attached"]:::gate
    P --> C["Confirmation unresolved"]:::contract
    U --> C
    U -.-> D["Diagnostic reruns only<br/>20 ms delivery budget"]:::gate
    D --> E["Strict retry<br/>Both calls late"]:::gate
    D --> F["Bounded retry<br/>Both hit iteration cap"]:::gate
    D --> G["Selective retries<br/>Fixed clock 8 of 8"]:::record
    G --> W["Measured delivery<br/>No method qualified"]:::gate
    classDef contract fill:#e8f1f8,stroke:#496985,color:#13283b,stroke-width:1.5px
    classDef execution fill:#14364b,stroke:#168aad,color:#ffffff,stroke-width:1.5px
    classDef record fill:#eef5f4,stroke:#2c7a7b,color:#123b3c,stroke-width:1.5px
    classDef gate fill:#fff3dd,stroke:#9c6a19,color:#533600,stroke-width:1.5px
```

The accepted parent answers which change earned the next test. The last
observation answers where that test ended. In the second reserved trial
the supervisor refused three successive commands. There was no observation
of release or recovery. The [reader](examples/qualification/contact_transition/README.md)
keeps that distinction even after the producer is gone.

The [solver trace](docs/experiments/results/contact-transition-2026-12-14/README.md#why-the-supervisor-stopped)
explains the refusal. Three updates reported `solved` while exceeding the
controller’s row tolerances. A stricter retry finished both exposed tasks
under the simulated clock. The two calls took 42.26 and 34.18 ms on the
host, against a 20 ms deadline. The shorter retry exhausted its iteration
budget. A usable correction must satisfy both checks on the same command.

I also found a reason to check the next operation explicitly. A station
could tolerate more measurement error after a change of conditions, yet
the previously chosen command rule missed one possible target. The
[reference experiment](docs/experiments/results/contact-transition-2026-12-14/README.md#a-wider-range-can-still-lose-a-frozen-rule)
computes a command for each reading or shows why none can work. The
scope is a finite simulation and a bounded measurement model.

![Both rules passed on the third panel. One retained more margin for a change in the command intervals.](docs/experiments/results/contact-transition-2026-12-14/margin.svg)

I computed the [remaining margin](docs/experiments/results/contact-transition-2026-12-14/README.md#remaining-margin-after-the-third-panel)
after both rules passed. It measures how far the command limits could
move inward together while preserving the decision on these trials.

## What survives a missed command

The robot has 20 ms to return each new command. I tried solving the
same control problem a second time only when a numerical answer missed
the controller’s row limits. Retrying immediately and waiting until
the last opportunity both completed all eight exposed tasks on a fixed
clock. Waiting took two extra solves instead of 22. When I delayed
one job at six different positions, the immediate policy finished all
six. Waiting finished two.

The [measured comparison](docs/experiments/results/command-delivery-2026-12-14/README.md#a-better-numerical-answer-can-arrive-too-late)
changed the question. All seven late calls occurred on jobs that
used no retry. **What should the controller do with a sensor reading
when its command cannot reach the robot in time?**

![The two G1 trials received the same temporary torques. With the full filter update the robot finished. With only the timestamp it fell.](docs/experiments/results/command-delivery-2026-12-14/observation.svg)

In this pair I kept the temporary torques identical and changed how the
controller processed one sensor packet. The next issued command
changed. One simulation ended in a fall at 9.58 seconds. The other
completed setdown, withdrawal and inspection.

**The trajectory reproduced. The timing result did not.** The filter
used 0.528 ms of the modeled 0.656 ms available. In an
[installed repeat](docs/experiments/results/command-delivery-2026-12-14/INSTALL.md) on the same
machine, it took 0.800 ms. Both simulations used the same imposed
schedule. A deployable controller would have to handle that overrun.

I expected processing the observation alone to reproduce four
trajectories. It reproduced three. In the fourth, the controller
[recorded the foot position one release later](docs/experiments/results/command-delivery-2026-12-14/README.md#a-reference-that-depends-on-one-reading).
That moved its reference by 0.228 mm even though both runs finished.
The difference was visible in the actions before it was visible in
the simulated motion.

Which part of the packet mattered in the fall? The filter uses inertial readings
before it corrects the estimate with foot measurements. In a
[follow-up](docs/experiments/results/command-delivery-2026-12-14/AUDIT.md) the robot
finished even when I omitted that correction and advanced the estimate
with the preceding inertial reading. I expected the timestamp alone
to fail again if I moved the delay one release earlier or later.
It succeeded both times.

The [158 original trials](docs/experiments/results/command-delivery-2026-12-14/README.md) include imposed
timing tests and separate measurements of host computation. No method
met the full timing and task requirements. I kept fresh confirmation
closed.

## When can the robot try again?

I measured a command that took **16.78 ms** inside the policy and
**24.83 ms** to reach a checked result in a second process. The deadline
was 20 ms. The robot still finished the simulated tray task.

That difference matters in both directions. A timely return from the
controller can precede a late delivery. A late reply can also describe
a command the receiver had already checked in time. I kept the sender
occupied until its reply in both cases.

![The 180 g simulation lost two commands. A sender free at 40 ms used the next observation and finished. One nanosecond later the third refusal ended the run.](docs/experiments/results/actuator-receipt-2026-12-14/recovery.svg)

In this [controlled pair](docs/experiments/results/actuator-receipt-2026-12-14/README.md#the-recovery-window)
I held every other service time fixed. At exactly 40 ms the robot
could use the observation at release 531. It set the tray down,
withdrew both hands and reached inspection height. One nanosecond
later the supervisor had to refuse a third command. The shorter
run leaves the rest of the task unresolved.

The one nanosecond tests the rule in simulation. The [local measurement](docs/experiments/results/actuator-receipt-2026-12-14/WORKLOAD.md)
put the sender more than 22 ms beyond that boundary. Even an immediate
reply after validation would have been too late.

**Could the fallback still see the robot?** I [withheld the proposal](docs/experiments/results/actuator-receipt-2026-12-14/OUTAGE.md)
and kept the sensor stream running. The receiving process prepared one
fallback in time. While it waited, it missed the next two. Computing
directly at the sensor input met all three deadlines, as did a separate
process. Both runs ended at the third refusal. Access to a current
observation preserved the fallback. It could not finish the task.

[Recompute the 28 simulations](#review-receiver-timing) · [Check the timing evidence](examples/qualification/actuator_receipt/README.md)

## Should Ricci reuse a late solution?

The [sensor experiment](#what-survives-a-missed-command) showed how one
reading could change the next command. I left sensor processing unchanged.
I changed what the optimizer remembered. By the time the receiver
rejects a late command, the optimizer may already have saved its solution
as the starting point for the next call.

On [one development run](experiments/ricci_state/DEVELOPMENT.md), keeping it
led to a stop after 330 intervals. Restoring the exact vector from just
before the call let the robot finish all 800. Starting every solve without
a previous solution worked too. The sensor updates stayed in place.

I [tested five policies](experiments/ricci_state/README.md) on ten new resets.
Each column below shares a sensor seed and a sole friction setting
across all five policies. At the indicated intervals the worker had to
wait until the job was at least 41 ms old before replying. The receiver
allowed 20 ms. A full service required setting down the tray, withdrawing
both hands and returning for inspection.

![On ten paired G1 resets the original controller finished seven times. Feedback alone, clearing and always starting cold each finished nine. Restoration finished eight.](experiments/ricci_state/services.svg)

Look at the column with delays at 226 and 229 and friction 0.65.
Restoring and clearing both finished where feedback alone stopped.
The feedback run ended after **70 intervals**. A different response to
the planned delay at 226 cannot explain that win.

Feedback alone was the control for the cost of the new protocol.
To [advance](experiments/ricci_state/PLAN.md#evidence-and-decision), a change
to solver memory had to beat it with measured costs and again with only
the assigned delays. No change cleared the first comparison. In the
second, all five policies finished all ten services.

[All eight unresolved stops](experiments/ricci_state/MEASUREMENTS.md#eight-terminal-sequences)
ended in three consecutive timing losses. In [one of those runs](experiments/ricci_state/deadlines.svg)
the controller entered the call at 22.97 ms. Even an immediate answer
would have missed the deadline.

[Check the records and figures](#review-command-timing-and-controller-memory) · [Compare paired outcomes](experiments/ricci_state/MEASUREMENTS.md#sensitivity-to-the-ten-blocks)

### Why did the call take 32 milliseconds?

I assigned a wait to one controller call and extra computation to
another. The receiver saw nearly the same elapsed time. The CPU clock
on the worker thread separated the two.

![Two calls took about 32 ms. One spent 3.15 ms on the CPU and the other spent 28.41 ms.](experiments/ricci_deadline/clocks.svg)

This pair was chosen after the [controlled comparison](experiments/ricci_deadline/DIAGNOSIS.md).
Across four runs, the rule using both clocks identified all 48 single
delays or shams. Elapsed time alone identified 32 and left 16 unresolved.
The clocks alone cannot explain why a thread had to wait.

I then [gave the worker a second job](experiments/ricci_deadline/README.md).
During four of six fresh resets it had to verify 106 archived runs
while the simulated robot served a tray. The other two resets had no
extra work. All three schedules finished every requested check on time.
The robot completed six services with batch verification, four when
the worker paused every eight files and five when it paused according
to elapsed time. Both alternatives eliminated missed starts.

All three stops ended in [timely commands that failed the same ankle
check](experiments/ricci_deadline/FOLLOWUP.md). A separate calculation
found a vector inside every row tolerance in each distinct case.
I used those cases to test a second solve on the same problem.

### Did a second solve save the task?

The optimizer and the controller checked different quantities. The
optimizer used the largest constraint scale to set a global threshold.
Ricci checked the right ankle against its own tolerance. All six
[reconstructed proposals](experiments/ricci_recovery/README.md#why-ricci-refused-the-command)
passed the global primal test and failed the ankle check.

![The six ankle errors fell between the controller tolerance and the global primal threshold.](experiments/ricci_recovery/ankle.svg)

I left both the ankle limit and the 20 ms deadline in place. When
a proposal failed a row check, the [worker](experiments/ricci_recovery/DESIGN.md)
could continue the original solver or try a second one, PIQP.
On [eight fresh resets](experiments/ricci_recovery/README.md#eight-paired-resets),
the receiver validated all twelve PIQP retries on time. The simulated
drive applied each one interval later. The robot finished the same
six services with either retry policy or the original fallback.

Using PIQP throughout led to two falls. On each of those resets I
[changed the delivery time of a single reply](experiments/ricci_recovery/FOLLOWUP.md).
With that reply on time, the robot finished. With it late, the
entire fall repeated. The original controller finished both ways.

### How early did Ricci have to act?

On both runs the left foot lost reliable contact just as the
robot began shifting weight onto it. I lowered the landing target
by another 2 mm. The foot stayed loaded and the robot finished
[both services](experiments/ricci_warning/README.md). Delaying that
change by 20 ms lost both recoveries. On a third reset only the
later request worked among the times I tested.

![The earlier request finished two services. Waiting one cycle finished the third.](experiments/ricci_warning/load.svg)

In one run Ricci knew about the missed command at job 32. The
warning came at job 366, **6.68 seconds later**. How could both
requests save the tray? The correction needed a landing position.
Ricci only fixed that position after three consecutive readings
confirmed that the foot was carrying weight. Both requests changed
the command at 366. The joints received it at 367.

That explains why an earlier request bought no time in the
[two measured recoveries](experiments/ricci_warning/MEASUREMENTS.md).
Under [controlled timing](experiments/ricci_warning/README.md#what-the-controller-could-tell),
the warning avoided all nine unnecessary requests. Could it improve on the OSQP controller I kept? All three OSQP
attempts in the [measured comparison](docs/reviews/progress-2026-12-15/README.md#when-did-the-correction-reach-the-joints)
stopped on timing losses. I left that question open and stopped
before drawing new resets.

### Was the fallback ready?

I went back to five interrupted services on the controller I kept.
Across the final fifteen chances to issue a command, seven jobs
never started. Seven more were past the 20 ms deadline before the
solver could begin. That left one job where a faster solve might
have helped on the recorded schedule.

The driver could still use a fallback. I ran two pairs on one exposed
reset and held one reply in each pair. Both times the driver had
the fallback within 0.43 ms. **All four services finished inspection.**

![Both delayed replies missed the 20 ms edge at job 325. The driver had already computed the fallback.](experiments/ricci_service/receiver.svg)

What if the driver itself wakes late? [Three earlier services](experiments/ricci_service/README.md#what-the-clocks-say)
finished even though a required fallback calculation began after its
deadline. The simulator waited. The records cannot say what a motor
would have done at the edge.

I also [halved the physics step](experiments/ricci_service/README.md#does-the-landing-decision-survive-a-smaller-step).
The experimental controller finished four of twelve cases at either
step. Only one landing correction still rescued a task at both.
The retained controller stopped once, before the correction could
change a target. I kept the controller and closed the warning study
on these resets.

### Can the receiver work while the driver waits?

I held the observation driver past the 20 ms deadline and gave the
receiver another way to read the same joint velocities. It could
prepare the usual fallback without waiting for the driver. On three
exposed resets it had the command ready within 2.22 ms. All three
simulations finished with a command at every deadline.

The [same tray motion](experiments/ricci_receiver/README.md) can
conceal different timing. In one pair, both runs followed the same
trajectory through inspection. One had its fallback at 2.215 ms.
The other waited until 24.774 ms.

![All 45 simulations. Direct access covered all three 22 ms driver delays. It also had stops in ordinary and worker-delay trials.](experiments/ricci_receiver/availability.svg)

Across the [45 attempts](experiments/ricci_receiver/MEASUREMENTS.md),
31 finished and **17 finished with a command at every deadline**.
The direct route lost ordinary and worker-delay comparisons. Delaying
the shared source left every route empty wherever the challenge was
reached. Three unresolved attempts overlapped laptop sleep. I kept
those records and the existing controller.

### When can the next command arrive?

In one of those stops the receiver already had both commands by
5.627 ms. Integration ended at 7.494 ms. The port stayed open until
42.061 ms. By then the **next** command was already late. The original
record never said when the wait returned.

I [instrumented the loop](experiments/ricci_schedule/README.md)
and held it in three places. On one pair of runs the next sample
was already in the simulator queue when the hold began. The controller
still needed another turn of the loop to read it. Both waits missed
the next deadline. The same thing happened when I held the loop
before capture and at the return from the wait.

![Time from the assigned release to the next sample, seal and backup publication in eight measured G1 runs.](experiments/ricci_schedule/timing.svg)

Across [40 attempts](experiments/ricci_schedule/MEASUREMENTS.md),
36 finished inspection and 22 also had a command at every
deadline. The shorter wait lost one comparison and won none. The
original delay remains unexplained. I kept the staged wait and OSQP A.

## What reached the joints?

The receiver had checked the command. The simulator still held the
requested torque. I interrupted the drive to all 29 joints for 10 ms
inside one 20 ms interval and recorded what the joints received.

I paired interruptions so that the lost time, its center and its spread
matched exactly. In the first pair below, the longest interruption
also lasted 6 ms in both runs. **One robot fell. The other set down
the tray, withdrew both hands and completed the inspection.**

![Four interruptions under the same held command. Trials 15 and 16 disagree at all three local integration steps. Trials 17 and 18 disagree only at 2 ms.](docs/experiments/results/g1-latch-2026-12-14/drive.svg)

I tried to make that result disappear. Moving the interruptions one
command earlier or later gave eight completions. Keeping them in place
and halving the integration step removed the second split. At a quarter
step the first pair still disagreed. The time of the fall moved.

That changes what I would record. For this binary fault, eight ordered
bits preserve the entire interruption between two known powered ends.
A receipt and even the three exact summaries can leave the task
unresolved. The result concerns a [simulated G1 with imposed timing](docs/experiments/results/g1-latch-2026-12-14/README.md).
I have no corresponding measurement from a physical drive.

[Review all 60 runs](#review-actual-simulated-drive) · [Try the measurement rule](examples/qualification/g1_latch/README.md)

### Which reading would settle it?

For the first pair, the answer was one reading **5 ms into the hold**.
With the three exact summaries already available, zero drive there
identified the fall. Powered drive identified the completion.

Then I gave the observer an uncertain clock. At a marker uncertainty
of ±1 ms, a reading stamped 5 ms could belong to the slot starting
at 6 ms. Both histories could now explain the same reading.
Could I use a different reading from the same recorder? **At 7 ms,
yes.** Both slots that reading could reach carry power in one run
and lose it in the other. Widen the marker bound by a nanosecond
and allow the clock rate to vary within 100 parts per million.
Even all eight readings can then agree across the two histories.
The [installed reader](examples/qualification/g1_observation/README.md)
returns the common record and the study shows how each clock fits it.

For a new recorder I would keep the ordered readings. At exact timing
they resolved all 19 simulated cases without the summaries. A simple
enumeration reached the same decisions faster. The remaining test
is whether an actual instrument measures applied effort with the
required timing and coverage.

[Inspect the clock boundary and all 11 additional simulations](docs/experiments/results/g1-observation-2026-12-14/README.md)

## Can one offset explain every reading?

If a reference is slightly misplaced, its error affects every reading
made against it. How much of a failure could that explain?

I returned to the [camera images](experiments/camera_calibration01/README.md)
and kept the original fits. At a half-pixel limit, considering each corner
separately ruled out 12 of 39 image and model combinations. Requiring
one translation for the entire image ruled out 27. **Checking pairs gave
the same answers** at both limits I had chosen.

I then checked where the simpler rule stops working. In the example below,
every pair of the 54 corners admits a translation at 0.54 pixels.
Corners 44, 13 and 20 together rule out any single translation.

![Three possible offset regions overlap in pairs but have no common point.](docs/experiments/results/planar-reference-2026-12-14/translation.svg)

The [reader](examples/qualification/planar_reference/README.md) returns
the three readings and a proof another engineer can check without
running the search. The [study](docs/experiments/results/planar-reference-2026-12-14/README.md) explains
why the result can change with just 0.016 pixels of additional local
uncertainty. These are pixel residuals. The experiment leaves physical
placement accuracy open.

I also checked whether a single unreliable corner could explain the
half-pixel conflicts. **21 of 27 survived every single omission.** The
six exceptions came from two locations repeated across three models.
[Inspect the two locations and the whole-image check](docs/experiments/results/planar-reference-2026-12-14/README.md#would-one-unreliable-reading-explain-it).
I kept the fits fixed. A change to a raw detection would require a refit.

## Can one setting work on every reset?

I wanted a simulated Panda to send fewer commands without losing a
lift, finishing later or using more updates on any reset. The policy
still runs every 50 ms. When the new command is close to the last one,
the receiver can repeat the previous input once.

On three development resets, the best fixed threshold used **107 updates**
and finished all three lifts. On 32 further resets it saved 307 updates
over sending every command. Both runs completed 31 lifts in 1,392 policy
calls. Those totals concealed six slower completions.

Was it just the threshold I chose? I found three resets where **each
pair has a setting that works, yet no single setting works for all
three**. Even giving up the limit on delay within the three-second task
leaves the conflict intact.

![Three pairwise settings each miss a different requirement. The failure intervals cover the entire threshold range, including exactly 2.](docs/experiments/results/lift-threshold-2026-12-14/conflict.svg)

The middle column shows why. Repeating two commands changes the motion
enough to require three more policy calls. The lift takes **44 updates
against a limit of 43**. The [full proof](docs/experiments/results/lift-threshold-2026-12-14/README.md)
checks the intervals between the displayed settings. An ordinary
script agreed. This measures commanded updates in simulation. Network
savings and physical behavior remain unmeasured.

I then let the sender choose once, using a copy of one number from the
first command. How accurate must that copy be? With two settings the
first conflict appeared at an error of 0.00473. Allowing intermediate
settings moved it to **0.04667**. At that point five resets can give
the same reading and no setting works for all five. The [exact bounds](docs/experiments/results/lift-threshold-2026-12-14/ORDER.md)
apply to this simulated panel and a hypothetical error in normalized
command units. I checked both sides of the second bound with 71 direct
runs, including the controls.

I then froze a rule learned on 32 new resets and tried it on another
32. It sent **67 fewer updates**, completed 31 lifts against 30 for
always sending, and delayed no lift both completed. I rejected it.
The one remaining miss was also part of the task.

Could a better choice have saved it? On that reset, alternating
commands lifted the cube in 47 calls. On a nearby reset, alternation
took 44 calls where only 43 were allowed. If the copied coordinate
can be wrong by **20387/8388608** normalized units (about 0.00243), those two
resets can give the same reading. Among the five settings tested,
they require incompatible choices. The [two-pair calculation](docs/experiments/results/lift-sender-2026-12-14/README.md)
shows exactly when a second violation becomes unavoidable. I derived
it after the test. These are simulated lifts and an imposed error
model.

![The first two pairs that require opposite choices. At the first midpoint one violation becomes unavoidable, and at the second midpoint two do.](docs/experiments/results/lift-sender-2026-12-14/pairs.svg)

[Review the evidence without the policy or simulator](examples/qualification/lift_threshold/README.md)

With the [same send quota](docs/experiments/results/lift-sender-2026-12-14/README.md#the-equal-budget-result-went-against-the-fitted-rule),
the best fixed trigger violated the requirement on 10 resets, the best
periodic rule on 12 and the robust rule on 15. All three failed. The 31/32
result above still fails its original requirement.

## When eight resets agree

I reduced the translation commands of a frozen Lift policy by 5%.
The cube finished above the required height in **109 of 120** simulations,
one more than required. But it also had to get there early enough.
The old policy did that 108 times. The new one could lose at most six.

The short procedure checked 32 required resets and sampled eight from
the earlier 88. It saw one loss on the 32 and none on the eight. Keeping
the other 80 answers from the old policy gave **107 early lifts**. Checking
every reset gave **101**, one below the limit.

![Each column contains eight paired resets. The sample missed all six losses in the remaining archive. One more loss occurred in the required 32.](docs/reviews/progress-2026-12-15/probe.svg)

[Inspect the paired heights](docs/reviews/verification-2026-12-15/development/rows.jsonl.gz) ·
[Trace the sampling order](docs/reviews/verification-2026-12-15/frame.json) ·
[Check the figure](docs/reviews/progress-2026-12-15/README.md#paired-lifts)

The [N115 comparison](docs/reviews/verification-2026-12-15/README.md)
used 34 changes under three dependency declarations apiece. These 102
decisions shared the same 120 reset blocks. One exact shortcut worked.
After the required 32, stop only when **every possible completion gives
the same verdict**.

| Procedure on the fixed panel | Agreed with all-reset verdict | False approvals | False blocks | Unresolved | Candidate checks |
|---|---:|---:|---:|---:|---:|
| Exhaustive | 102 | 0 | 0 | 0 | 12,240 |
| Exact early stop | 102 | 0 | 0 | 0 | 9,843 |
| Dependency cache or SDK routing, each | 78 | 8 | 16 | 0 | 6,256 |
| Eight-reset probe | 99 | 3 | 0 | 0 | 9,360 |
| Guarded reuse | 102 | 0 | 0 | 0 | 12,156 |
| Guarded reuse plus rate decision | 24 | 0 | 0 | 78 | 12,240 |

The cache and SDK routing agreed with the exhaustive verdict on all 34
correct declarations. Both gave eight false approvals after mutations.
The three probe errors were the **same change** under three declarations.
The [cost ledger](docs/reviews/verification-2026-12-15/costs.json)
counts checks separately from complete engineering work. I withdrew
the agreement and cost claim in all seven development classes.

## How many pairs are enough?

Those 120 resets settle a question about a fixed list. For a future
reset, I need a model of how often the task succeeds. In the
[N116 comparison](docs/reviews/paired-2026-12-15/README.md), a good
change succeeds 97% of the time and preserves three earlier capabilities.
Each method had to support at least 90% success and rule out a loss of
five percentage points on every retained capability. These are simulation
thresholds. The existing [confirmation rule](docs/evaluation/CONFIRMATION_OBLIGATION.md)
still applies.

A pair disagrees when only one version succeeds on a check. Two versions
can have the same success rate and disagree often. Even at the same
disagreement rate it matters whether all three checks vary together.

![At 300 independent pairs and 12% disagreement, the fixed rule accepted 45.807% of good paths with independent endpoints and 76.955% with shared endpoints. The chart shows all four methods, unresolved rates and pairs per correct decision.](docs/reviews/progress-2026-12-15/rates.svg)

[Inspect outcome counts and stopping histograms](docs/reviews/paired-2026-12-15/paths.json) ·
[Check the error bound](docs/reviews/paired-2026-12-15/README.md#exact-error-accounting) ·
[Rebuild the charts](#replay-the-fixed-panel-and-paired-tests)

For one retained check at the fixed 300-pair look, the worst chance of
a false positive was bounded above by **4.55427%** over the full range of
disagreement under independent, identically distributed pairs. No method
reached 80% correct with at most 20% unresolved on every good and harmful
model. On the original grid, the first sizes that cleared a conservative
80% acceptance bound on good changes were 300, 600 and 900 pairs at 6%,
12% and 18% disagreement respectively. The grid left gaps between sizes.

What if the resets only look independent? I repeated each reset four
times under different labels in a deliberate misuse test. Every path
eventually triggered an alarm. The betting rule had already issued
**30,684 false approvals in 100,000 paths**. Verify where the independent
resets come from before allowing an early decision.

### Could a different stopping rule rescue 300 pairs?

A rule that stops early can always ignore the remaining observations.
I can therefore bound what any such rule could do by giving it the whole
record. For each retained check, consider a world where only that check
is at the five-point loss boundary. A rule that controls false approval
in all three must also control it when one world is chosen at random
for the entire experiment.

![Under the same information and error requirement, the 300-pair acceptance ceilings are 88.466%, 59.601% and 43.111% at 6%, 12% and 18% independent disagreement. At 12% with shared endpoints the ceiling is 79.148%.](docs/reviews/progress-2026-12-15/ceilings.svg)

The [power bounds](docs/reviews/paired-limits-2026-12-15/README.md)
rule out 80% acceptance at 12% and 18% disagreement under these laws.
The test sees only target success and three signed differences per
independent pair. Extra information or a better justified model could
change the answer. Quicker stopping can still save work.

A later calculation checked additional sizes. At 18%, **at least 668**
pairs are needed under the independent model. A fixed rule at **750**
has an analytical lower bound of **80.0127%** after allowing for alarms.
The minimum remains open. The registered cap and confirmation rule stand.
A larger study would still have to justify its cost.

## When the reference moves

The conveyor example tests two changes together. The slider tests a
sequence. **Can each revision improve on its predecessor while the system
breaks a requirement it met at the start?**

I gave a simulated slider half a second to travel 100 mm. Each new controller
had to reduce final error by at least 0.25 mm on every paired reset. Peak
speed could rise by at most 140 mm/s over the original controller. I kept
that limit fixed as the accepted controller changed. The chart shows the
first three proposals on the reset repeated throughout the campaign.

![On the 50 mm/s reset, final error falls from 6.629 to 3.384, 1.918 and 0.574 mm. Peak speed rises by 80.79, 120.96 and 153.47 mm/s. Only the third proposal exceeds the 140 mm/s allowance.](docs/experiments/results/succession-2026-12-13/speed-allowance.svg)

The [first two changes](docs/experiments/results/succession-2026-12-13/study/live.json)
had already raised peak speed by 120.96 mm/s. The third added another
32.51 mm/s. **It cut final error from 1.918 mm to 0.574 mm and exceeded
the original allowance by 13.47 mm/s.**

I killed a worker during the second change. Recovery retained the interrupted
attempt and started that trial again from reset. The second change passed.
The third failed the speed check and the fourth exceeded both speed and
overshoot limits. A missing final position left the fifth unresolved.
The second controller remained in use and met every requirement again
on the reserved final panel.

I then ran all six controllers at the [same 29 starting velocities](docs/experiments/results/succession-2026-12-13/PANELS.md).
All 29 had already appeared in the study. Keeping the 50 mm/s reset and
varying the other two gives 378 overlapping panels. Comparing peak speed
with the predecessor would have admitted proposal 3 on all 378. Comparing
with the original rejected it on every one. The panels share 174 simulations.
They show how the choice of conditions affects a decision. The original
decisions stand.

[Recompute the decisions](#review-the-controller-sequence) ·
[Inspect the evidence and costs](docs/experiments/results/succession-2026-12-13/README.md) ·
[Follow the recovery protocol](docs/ARCHITECTURE.md#a-persistent-requirement-across-changes)

### What the accepted controller leaves out

I [copied a stopped campaign](docs/experiments/results/verified-prefix-2026-12-14/README.md#two-valid-endings)
with one trial left in a proposal. I ran that trial in both copies and
withheld the final position in one. Both histories kept the same controller
and confirmed it on the last panel. Only one recorded a rejection.

```mermaid
flowchart TB
    accTitle: The same accepted controller can have two different histories
    accDescr: After five identical trials of one proposal, a controlled copy of the store withheld the last position. One history rejected the proposal. The other left it unresolved. Both confirmed the same earlier controller. Their checkpoints differ.
    A["One proposal<br/>Five shared trials"]:::record
    A --> B["Last position available<br/><b>Rejected</b>"]:::gate
    A --> C["Last position missing<br/><b>Unresolved</b>"]:::contract
    B --> D["Parent confirmed<br/>Checkpoint c3318dbb…"]:::execution
    C --> E["Parent confirmed<br/>Checkpoint 210220b4…"]:::execution
    classDef contract fill:#e8f1f8,stroke:#496985,color:#13283b,stroke-width:1.5px
    classDef execution fill:#14364b,stroke:#168aad,color:#ffffff,stroke-width:1.5px
    classDef record fill:#eef5f4,stroke:#2c7a7b,color:#123b3c,stroke-width:1.5px
    classDef gate fill:#fff3dd,stroke:#9c6a19,color:#533600,stroke-width:1.5px
```

Both archives contain 59 receipts. The reader refused each archive when
I supplied the other checkpoint. If I had kept only the controller, I
would have lost the distinction between a measured failure and an
incomplete test. Keep the [checkpoint](docs/experiments/results/verified-prefix-2026-12-14/fork/control.json) outside the store.

## Inspect the work

The review path follows the claim from implementation to evidence. Current
software tests, historical experiment outcomes and untested product proposals
have distinct scopes.

From a source checkout, run the small software proof after installing the
locked environment:

```sh
uv sync --frozen
make reviewer-proof
```

It checks an accepted normalization, rejects a wrong candidate, withholds a
decision when evidence is missing, and rechecks an exported packet after removing
the owner's source from its original path. Deployment remains unresolved. This is
an exposed software example; the [review guide](docs/REVIEWER.md) separates it from
the learned-policy experiments and the next cumulative-learning test.

| Question | Start here |
|---|---|
| Can a small probe miss a real loss? | [N115 development results](docs/reviews/verification-2026-12-15/README.md), [dependency mutations](src/nisayon/verification/frame.py) and [failure ledger](docs/reviews/verification-2026-12-15/anomalies.json). |
| What changes the power of a paired test? | [N116 exact calculation](experiments/paired_inference/exact.py), [stopping rules](experiments/paired_inference/rules.py) and [measured disagreement](docs/reviews/paired-2026-12-15/forward.json). |
| Can every pair pass without a shared setting? | [Run the Lift proof](examples/qualification/lift_threshold/README.md) or [inspect the three resets](docs/experiments/results/lift-threshold-2026-12-14/README.md). |
| Which earlier checks can a writer reuse? | [Follow a verified history](docs/ARCHITECTURE.md#what-a-session-can-reuse) and [inspect the 18 timed campaigns](docs/experiments/results/verified-prefix-2026-12-14/README.md). |
| Did the changed robot finish the next operation? | [Read the G1 campaign](docs/experiments/results/contact-transition-2026-12-14/README.md) and [recompute from signals](#review-the-contact-change). |
| How did the second controller stay accepted through three later proposals? | [Follow the accepted history](examples/qualification/succession/README.md#use-the-library) and [recompute the decisions](#review-the-controller-sequence). |
| Did the candidate fail, or was the input invalid? | [SDK and CLI decision path](docs/REVIEWER.md#read-the-decision) and [installed-wheel checks](docs/reviews/sdk-cli-publication-2026-12-13/README.md). |
| When can the next inspection stop? | [Replay a saved review](examples/qualification/sequential_audit/README.md#use-one-plan) or examine [the exact risk of an early decision](docs/experiments/results/sequential-audit-2026-12-13/README.md#the-decision-that-changes). |
| What runs, and where are its boundaries? | [Implemented modules and data flow](docs/ARCHITECTURE.md#implemented-code-and-data-flow), followed by the proposed architecture. |
| What makes a correction acceptable? | [Fresh-confirmation obligation](docs/evaluation/CONFIRMATION_OBLIGATION.md), [assessment code](src/nisayon/evaluation/confirmation.py) and [failure paths](tests/evaluation/). |
| What did the comparisons actually show? | [Results below](#what-the-experiments-found), [complete experiment index](docs/experiments/README.md), and each result's protocol, retained failures and reproduction commands. |
| Can this checkout reproduce the software checks? | [Development setup](docs/DEVELOPMENT.md), [locked dependencies](uv.lock) and [Linux/macOS checks](.github/workflows/ci.yml). Optional-stack and private-store skips remain explicit. |
| What checks support the published source? | [Session tests and installed review](docs/experiments/results/verified-prefix-2026-12-14/verification.json), [campaign tests and skips](docs/experiments/results/succession-2026-12-13/verification/gates.json), [installed reader](docs/experiments/results/succession-2026-12-13/verification/portable.json), [camera study checks](experiments/camera_calibration01/README.md#verification-and-limits), [numerical/control results](experiments/ricci_numerics04/RESULTS.md), [3 December source and diagram reconciliation](docs/experiments/results/progress-2026-12-03/README.md), and [earlier clean-clone checks](docs/experiments/results/main-refresh-2026-10-16/README.md). |
| What remains unproved? | [Current research decision](docs/RESEARCH_PLAN.md) and [next value test](#what-would-justify-the-next-experiment). |

## Latest progress

**16 December · a sample waiting in the simulator.**
The [receiver trace](experiments/ricci_schedule/README.md) follows
a sample from capture through the next publication. Six forced stalls
cost the next command under both schedules. All six tasks still finished.
The earlier unexplained stop remains in the record.

**16 December · when the driver had yet to read the sample.**
[Direct access to joint velocity](#can-the-receiver-work-while-the-driver-waits)
covered three imposed driver delays. A ready fallback still left one
run exposed to three numerical vetoes. [Changing the integration step](experiments/ricci_receiver/README.md#which-late-replies-mattered)
changed which schedule stopped.

**15 December · what was ready at the deadline.**
The [service reader](#was-the-fallback-ready) checked 99 simulated
histories, including 18 unresolved attempts. Of 392 fallback choices
after startup, 375 were ready, 16 were late and one remained uncertain.

**15 December · when the left foot took the load.**
A [2 mm correction](#how-early-did-ricci-have-to-act) saved two
simulated tray services with full PIQP. Asking immediately and
waiting for a warning changed the same command in each case.
[Three timing stops](experiments/ricci_warning/MEASUREMENTS.md#why-the-osqp-comparison-stopped)
left the comparison with the original controller unresolved.

**15 December · twelve commands recovered.**
A [second solve](#did-a-second-solve-save-the-task) recovered twelve
commands inside the original deadline. The [paired comparison](experiments/ricci_recovery/README.md#eight-paired-resets)
found no additional completed tray service. Ricci keeps its original
solver and fallback.

**15 December · a timely command can still fail.**
In [six paired resets](experiments/ricci_deadline/README.md#six-paired-resets),
the schedule with no late replies or missed starts completed five
services. The batch schedule completed six. The [three stops](experiments/ricci_deadline/FOLLOWUP.md)
led to one lower bound on right ankle roll acceleration.

**15 December · after a missed deadline.**
[One recovery](#should-ricci-reuse-a-late-solution) led to a comparison
of five policies for the next solve. Clearing the solution, always starting
cold and keeping it with feedback each finished nine of ten services.
Under the assigned delays alone, starting cold took 76% more iterations
than keeping the solution with feedback.

**15 December · what 300 pairs can reveal.**
An [analytical follow-up](#could-a-different-stopping-rule-rescue-300-pairs)
bounds every rule with the same information and error requirement.
It also identifies a limitation of the abstract model. In the original
Lift scoring, a sustained hold implies a successful finish. The bound
persists when that relation is enforced.

**15 December · independent resets.**
I [reconstructed 15 forward changes](docs/reviews/paired-2026-12-15/README.md)
from 2,040 simulator records. Twelve exceeded 6% disagreement on at least
one retained check. In nine cases the difference in success rates alone
forced it. Deliberately harmful changes tell us little about the sample
size needed for a good repair. The [comparison](#how-many-pairs-are-enough)
keeps these observations separate from its synthetic paths.

**15 December · 0.3.0rc8 and the cost of reuse.**
Two readers assumed a source installation, causing 15 failures in the
installed 0.3.0rc7 suite. The [corrected installation](docs/reviews/verification-2026-12-15/COMMANDS.md#installed-results)
passed 3,427 tests with 126 skips. In the [fixed-weight study](#when-eight-resets-agree),
exact early stopping used 2,313 fewer checks than guarded reuse at the
same finite decisions. No complete owner cost was observed.

**15 December · a missing final measurement.**
The old inventory reader called a record ready for comparison even
when its last task outcome was absent. [0.3.0rc7](docs/reviews/coverage-2026-12-15/README.md)
checks each recorded step and names the first gap for each affected field.
A direct scan and Nisayon both caught all 11 constructed faults.
The full evaluator still needs the original evidence to decide the change.

**15 December · when a passing stage misleads the reviewer.**
A change can pass investigation and fail confirmation. The
[0.3.0rc6 source candidate](docs/reviews/decision-2026-12-15/README.md)
checks the entire change against a separately supplied receipt digest.
Four damaged records prompted software adoption in the previous reader.
Both corrected review paths refused all four and retained the valid adoption.
The [comparison with unfamiliar engineers](docs/reviews/decision-2026-12-15/DESIGN.md)
is still open.

**14 December · can another engineer check the decision?**
In the [0.3.0rc5 source candidate](docs/reviews/sdk-discovery-2026-12-14/README.md),
`nisayon review` identifies the packet, checks the supplied digest and
selects the reader. It tells you when a study needs its own source
or a separately retained checkpoint. I kept the earlier slider reader
intact after a change to two shared files prevented it from reading
the original campaigns. [Try a rejected change](docs/QUICKSTART.md#run-a-change-that-fails-confirmation).

**14 December · what survives the next resets?**
The [0.3.0rc4 source candidate](docs/experiments/results/lift-sender-2026-12-14/README.md)
checks a frozen rule on the next 32 simulated lifts. The same reader
separates a wrong choice from an observation that could never decide
between two required actions. The v0.2.0 release predates this path.

**14 December · which settings can a failed run rule out?**
The [0.3.0rc3 source candidate](examples/qualification/lift_threshold/README.md)
checks a [conflict across three lifts](#can-one-setting-work-on-every-reset)
without running a search. The full review compares 488 simulated
episodes with a separate interval calculation.

**14 December · one reference across many readings.**
The [0.3.0rc2 source candidate](examples/qualification/planar_reference/README.md)
adds a [checkable planar measurement decision](#can-one-offset-explain-every-reading).
An ordinary disk intersection calculation agreed on all 96 comparisons.

**14 December · how precisely must the drive be observed?**
I added a [portable observation review](examples/qualification/g1_observation/README.md)
to the 0.3.0rc1 source candidate. It checks one clock against the whole
record. Eight partial losses produced readings outside the binary model.
The reader left all eight unresolved even though the simulated tasks finished.

**14 December · one command, two outcomes.** I checked all nine pairs
that shared three timing summaries in two simulated tray histories.
The [actuation study](docs/experiments/results/g1-latch-2026-12-14/README.md)
retains both falls, the installed repeats and the finer integration
that removed one of the differences. The reader can leave a task
unresolved when one wrong observation would reverse its verdict.

**14 December · a deadline for the next attempt.**
I added [receiver timing and a separate reader](docs/experiments/results/actuator-receipt-2026-12-14/README.md).
All eight ordinary runs completed. Three commands reached validation
late. When I charged the entire recorded workload, a later delay
overturned one apparent recovery. The [installed repeat](docs/experiments/results/actuator-receipt-2026-12-14/README.md#installed-repeat)
matched both trajectories and recorded two additional misses.

**14 December · one observation can change what happens after a missed command.**
I added [two command clocks and an independent review](examples/qualification/command_delivery/README.md).
Across seven exposed interruptions, keeping one pending input completed
six tasks with newly measured processing times after each interruption.
Skipping occupied releases completed three. The [comparison](docs/experiments/results/command-delivery-2026-12-14/README.md#keep-one-pending-observation)
retains the remaining stop, the fall and the shared histories.

**14 December · the last accepted recipe and the last observed state.**
I added a [G1 contact and controller workflow](examples/qualification/contact_transition/README.md).
The full script, dependency-aware script and engine agreed on all 12 entries.
The latter two each ran 30 trajectories. The script was faster. On a
separate live sequence the first change advanced, the next failed and
[confirmation remained unresolved](docs/experiments/results/contact-transition-2026-12-14/README.md#live-history-and-fresh-conditions).

**14 December — spend less time rechecking the same evidence.**
I traced the cost of opening a campaign to repeated decoding and scoring
of earlier trials. A [local session](examples/qualification/succession/README.md#reuse-a-verified-history)
now compares their bytes and checks every new receipt. The same 63-trial
sequence took **2.310 s instead of 4.922 s** at the median. All 18 archives
reproduced the original readings and decisions. Every run still executed
all 63 trials. [Results and limits](docs/experiments/results/verified-prefix-2026-12-14/README.md).

**13 December — keep the original requirement through successive changes.**
The [new campaign](examples/qualification/succession/README.md) binds each proposal to the
accepted controller and the complete history of attempts. Two changes
advanced, two failed and one remained unresolved. In a
[separate repeat](docs/experiments/results/succession-2026-12-13/PANELS.md#outcome), the fifth proposal
passed 276 of 378 panels. At one starting velocity its gain was 0.24990007 mm.
Rounding to 0.250 mm before applying the rule would have counted **24 extra
passes**. The reader compares the measured values before formatting them.

**13 December — distinguish a rejected change from an invalid request.**
An invalid case could make `nisayon qualify` exit with the same status as a
failed candidate. Both [qualification commands](docs/QUICKSTART.md#exercise-rejection-and-reuse)
now return exit 2 for the malformed cases and reserve exit 1 for a valid
rejection. The [installation check](scripts/verify_installed_sdk.py) runs the
packaged example, compares both commands with the SDK and rechecks the
exported result after the original source moves. See the
[verification record](docs/reviews/sdk-cli-publication-2026-12-13/README.md).

**13 December — when can an inspection stop early?** A
[runnable audit](examples/qualification/sequential_audit/README.md) tests a conveyor and
camera change on a fixed set of accepted episodes. If every episode passes,
32 reviews suffice to preserve the 40-review decision. A statistical rule stops
at 13. That difference carries risk. With nine failures against a limit of
eight, the statistical rule supports the frame in 2.498% of random orders.
The [80 comparisons](docs/experiments/results/sequential-audit-2026-12-13/README.md)
include a conventional implementation that matches the SDK on all 16 cases
and the same 247 label requests. The example stays optional. Required fresh
confirmation still runs, and complete engineering cost remains unknown.

**13 December — reassess the next engine step.** The
[research review](docs/engineering/ENGINE_REVIEW_2026-12-13.md) maps all 25
engineering areas and the SDK and CLI against retained evidence and current
public alternatives. Combined-skill validation and sequential policy evaluation
already have strong comparators. The review led to the optional inspection
example above. Exact controls expose optional-stopping and session-confounding
failures; 318 focused tests and a fresh installed-wheel reviewer proof pass.
These are software and research results, with no new physical or complete-cost
advantage established.

**13 December — qualify the combined change.** The
[72-record study](docs/experiments/results/compound-change-2026-12-13/README.md)
retains 19 adoptions, one rejection and four unresolved decisions per arm.
Existing Nisayon, a competent dependency workflow and full rerun reach the same
decisions. Each makes 46 analytic observation calls. The useful deliverable is
a reproducible example and separate reader; the result does not justify a new
selector. The [finite proof](docs/experiments/results/compound-decision-proof-2026-12-13/README.md)
adds shared-error, incompatible-evidence and confirmation controls through the
existing engine. The [research assessment](docs/engineering/COMPOUND_EVIDENCE.md)
connects the result to prior work and the independent owner comparison still required.

**7 December — third Retriever contribution merged.** Linfeng merged
[PR #29](https://github.com/openretriever/retriever/pull/29) as `b6764a5` at
02:04 UTC, after #3 and #23 on 6 December. All seven accepted files match the
tested head. Merged-commit CI passes, including its documentation build; the
separate documentation workflow was cancelled. The
[merge readback](docs/contributions/review-2026-12-07.md) records the exact source,
checks and count. The
[Retriever investigation](docs/experiments/results/retriever-sync-2026-12-06/README.md)
reproduces dropped zero and negative timestamps in an actual multiprocessing
worker. The correction preserves all 14 changed-condition records; original
source preserves nine. The final 6 December local suite passes 642 cases with
two skips. Upstream acceptance is verified; physical and owner-value claims
remain open.

**6 December — preserve the episode behind an evaluation score.** The
[GR00T investigation](docs/experiments/results/groot-terminal-2026-12-06/README.md)
reproduces terminal metadata crossing an automatic reset boundary. A small
amendment to the existing author's quota correction passes 39 relevant tests
with one explicit skip on each of two Gymnasium versions. Four changed-condition
cases pass with the amendment and fail on the original source in each version.
The [amendment and reproduction are delivered](https://github.com/NVIDIA/Isaac-GR00T/pull/819#issuecomment-7460914370)
on the existing PR.
These are native software checks with constructed tasks; robot performance,
upstream acceptance and owner value remain unmeasured.

**6 December — qualify what the training reader receives.** The
[LeRobot sharding investigation](docs/experiments/results/lerobot-sharded-2026-12-06/README.md)
reproduces worker, path and temporal-index failures. A local amendment passes
1,385 numeric rows, 58 video-bearing rows and seven native regressions; both
PyAV and TorchCodec preserve the tested identities. Three equal-count video
substitutions are detected. The result is local software qualification, with
fresh constructed confirmation. The amendment and reproduction were
[submitted on the author's existing PR](https://github.com/huggingface/lerobot/pull/5627#issuecomment-7455365031).
The author adopted the corrections and requested a rerun: his `f8bb64e` passes
all seven tests with zero skips and the same native-reader fixtures. The
[confirmation](https://github.com/huggingface/lerobot/pull/5627#issuecomment-7460486389)
is delivered; maintainer acceptance and owner value remain open.
On 14 December the [separate worker commands](docs/experiments/results/lerobot-sharded-2026-12-06/worker-handoff/README.md)
preserved all tested rows with correct placement. Five other placements of
three intact workers changed row order. The proposed check caught all five.
A worker that read a different source still passed that check.
The [contribution review](docs/contributions/review-2026-12-06.md) also records
merged Retriever #3 and #23. Linfeng merged the follow-through after confirming
the fix; its four files match the tested candidate and merged-main CI passes.

**5 December — the next camera-change case.** The
[roadmap review](docs/engineering/ROADMAP_2026-12-05.md) compares current research
with retained experiments and recommends one recorded camera-change case through
the existing qualification SDK, after data and decision admission. Independent
physical references, complete owner cost and Ricci's controller regression gates
remain open. This is a research decision; no new experiment or advantage is claimed.

**4 December — camera fit and physical measurement.** The
[camera comparison](experiments/camera_calibration01/README.md) retains 13 public
images, 27 fits and 216 checked pose hypotheses. A flexible model improves
training fit but worsens held-out error; all successful fits remain ambiguous
under a common scale change. The [assessment](docs/engineering/CAMERA_CALIBRATION.md)
supports task-specific calibration qualification, with metric acceptance unresolved
until independently measured references and the actual camera are available.

**4 December — numerical accuracy and physical behavior.** The
[solver comparison](experiments/ricci_numerics04/README.md) reconstructs 34,916
commands, publishes 1,692 captured QP instances and audits 40,608 solver trials.
PIQP passes every captured numerical instance, but 68 new native runs lose
previously completed tasks under both clocks. Both substitutions are rejected.
The result makes the next gate concrete: preserve successful behavior while
investigating numerical escalation, then require fresh confirmation.

**3 December — predictions, measurements and execution.** The
[finite predictive module](docs/EDPI_PREDICTIVE.md) bounds regret and absolute
loss across supplied joint scenarios, with explicit admissibility and retained
ties. The [measurement tools](docs/engineering/README.md) audit captured UR data,
clock correspondence, bounded observations and repeatability. Both preserve
missing evidence. Model coverage and physical calibration remain separate gates.

The [68-run phase experiment](experiments/ricci_phase03/README.md) reproduces all
34 original trajectories. The candidate completes 19/34 versus 14/34, but loses
three prior completions and has five censored cases. **It is rejected for
promotion.** Numerical validity and nominal regression come before predictive
control or fresh confirmation. The [source review](work/research/edpi-predictive-2026-12-03/RESEARCH.md)
identifies close prior art and the limits of the current choice.

**27 November — execution receipts and the laboratory.** New v3 plans bind
completion to the declared native command and support externally supplied plan
and archive pins. These checks distinguish assignment consistency from trusted
execution and physical truth. The laboratory adds bounded local contact protocols
and [Ricci scientific inspection](experiments/ricci_brain02/OBSERVABILITY.md).
The completed Home, Products and Film source is now included, with five product
directions explicitly marked by availability. [Current interface](apps/instrument/README.md).

**24–25 October — full-weight real-data qualification, now visible in the system map.**
N100 completed native LongWAM updates on two A100 GPUs and 60 simulator executions
over 20 distinct task/state conditions. The released baseline and both candidates
succeeded in every declared condition; this is bounded integration evidence,
not an improvement result. FP32/BF16 describe storage arms, not different optimizer
precision. The [published packet](https://gist.github.com/manfromnowhere143/d76ce08ce521b36bcf4c15383d71a6f3/67283ffad2d72ccb42b73096b3daac4401646dcb)
retains original failures, corrected rendering conditions and all eight assessments.

The [current-state map](docs/STATE_OF_NISAYON.md) connects these results to the
original Ricci comparison, EDPI's negative selection result, Phase II's corrected
assigned-input reader, native policy transfer and upstream engineering. The
[dated journal](docs/PROGRESS.md) retains the full earlier milestones. Source
publication, website deployment, task acceptance and owner-value evidence remain
distinct outcomes. See the [publication checks](docs/experiments/results/progress-2026-12-03/README.md)
for this combined source rather than treating historical test totals as current CI.

## External corrections and open decisions

The [23 November retrospective](docs/contributions/retrospective-2026-11-23.md)
reconciles **58 attributable PR records**: 15 in Nisayon, 20 Daniel-authored
external PRs and 23 other-author PRs with linked review, qualification or adopted
issue reports. These are contribution records, not 58 independent discoveries.
The ledger keeps author identity, exact revisions, tests, maintainer decisions
and lasting upstream use separate. Private, deleted, inaccessible and unknown-account
work remain coverage limits.

The [3 December status snapshot](docs/contributions/status-2026-12-03.json)
refreshes all 61 ledger records, including three reference-only entries. It checks
PR metadata, not whether every reviewed patch remains in the latest code.
LeRobot #4943 and Expo-FT #2 are now closed without merging; the closure reasons
are not established by that metadata.

The strongest outcomes are retained fixes with executable failure evidence:
LeRobot's shutdown path, N-SCORE's binary sequential test, and the integrated
LongWAM corrections. GR00T's constant-statistics correction was incorporated
outside its original PR. Conversely, a merged PR can leave a reviewed defect
unchanged; the vla.cpp framing recommendation remains unadopted. Merge count
alone does not measure contribution value.

| Contribution | Retained disposition, with metadata refreshed 3 December | Evidence boundary |
| --- | --- | --- |
| [LeRobot #5295](https://github.com/huggingface/lerobot/pull/5295) · signal shutdown | Merged 19 November; owner-loop fix and four regressions retained | All four cases executed in final Full Tests. No model-validation claim. |
| [N-SCORE #5](https://github.com/dasnyder5/nscore/pull/5) · binary sequential evidence | Merged; corrected discordance calculation retained | 284/4096 to 4/4096 exact null rejections in the constructed six-pair case; 95 native tests. The paper's continuous test is separate. |
| [LeRobot #5008](https://github.com/huggingface/lerobot/pull/5008) · LongWAM integration | Merged; scoped processor/model corrections retained | Source-bound integration and native qualification; owner-reported task results retain their own provenance. |
| [GR00T #796](https://github.com/NVIDIA/Isaac-GR00T/pull/796) · constant statistics | Closed; maintainer-linked internal adoption | Daniel supplied qualification on another author's patch. Later upstream extensions were not rerun in this audit. |
| [Accelerate #4447](https://github.com/huggingface/accelerate/pull/4447) · owned FSDP source lifetime | Closed during a contribution-process transition; maintainer invited an update | Current-source CPU proof is local. Full integration and GPU claims remain open; no new submission is implied. |

The [6 December review](docs/contributions/review-2026-12-06.md) supersedes that
earlier contribution ranking. The [7 December ledger update](docs/contributions/status-2026-12-07.json)
retains its 61 attributable records and updates Retriever #29's acceptance:
#3, #23 and #29 are merged by Linfeng. Other threads retain their earlier
observation dates. LeRobot
#5627's author adopted the correction and regressions; the requested rerun
passes and its confirmation is delivered. The Accelerate
integration gate remains open. Upstream adoption and correspondence do not enroll
an owner in Nisayon's prospective value comparison.

[Contribution memory](docs/CONTRIBUTION_MEMORY.md) preserves the audited portfolio,
eight contrasting cases and five candidate procedures for later investigation.
It keeps technical results, adoption and measured benefit separate, retains
superseded work and corrected assumptions, and checks source bytes before reuse.
Prospective learning benefit remains unmeasured; merged work is evidence to learn
from, not a certificate that its procedure generalizes.

A finding from Nisayon's evaluation work was adopted in **arisole-eval 0.1.3**.
A constructed case had 30 seed-matched episode pairs but only one fully labelled
pair. The old gate counted all 30 toward its evidence threshold and returned
`REVIEW`/0. The maintainer reproduced the issue and shipped a correction; the
published release returns `INSUFFICIENT_DATA`/2 under defaults and passes all
12 retained controls.

The [case note](docs/contributions/arisole-label-coverage.md) links the executable
reproducer, proposed patch, maintainer response and release verification,
including three upstream tests left unqualified by missing configurations.
This is external adoption of a bounded software correction; robot performance
and comparative cost remain separate, unproved claims.

Later checks verified Arisole 0.1.4's 32 original tests against its source and
wheel, plus the 12 retained controls. Version 0.1.5 adds identity inference and
CLI overrides. A [new qualification](docs/experiments/results/identity-inference-001/README.md)
finds that incomplete labels can establish a whole-run identity. A local
one-module correction changes 34/56 passing controls to 56/56 and preserves all
38 original tests. The patch has not been adopted upstream; this remains software
evidence, with task outcomes and comparative value unproved.

| Boundary | Retained result | External status and limit |
|---|---|---|
| Terminal observations | [LeRobot](docs/experiments/results/terminal-observation-followthrough-001/README.md): same native CPU suite changes from 40 passes/eight failures to 48 passes. | [PR #4943](https://github.com/huggingface/lerobot/pull/4943) closed without merging on 2 December. A contributor's Windows fixture correction was incorporated; another contributor reports the same contrast on Thor, CPU only, without raw logs. No robot-task result. |
| Terminal action dispatch | [EXPO-FT](docs/experiments/results/terminal-dispatch-001/README.md): 8/24 to 24/24 selected native/source controls, continuing outputs preserved. | [PR #2](https://github.com/pd-perry/expo-ft/pull/2) closed without merging on 27 November. Real sampler threads with explicit policy/environment doubles; no full training qualification. |
| Replay identity and clock | [Retriever](docs/experiments/results/replay-identity-001/README.md): five to eight of eight session round-trips; restored clock reproduces a timing-sensitive decision. The [timestamp continuation](docs/experiments/results/retriever-sync-2026-12-06/README.md) preserves 14/14 assigned worker outputs versus 9/14 on original source. | Linfeng merged [PR #3](https://github.com/openretriever/retriever/pull/3) and [#23](https://github.com/openretriever/retriever/pull/23) on 6 December and [#29](https://github.com/openretriever/retriever/pull/29) on 7 December. The [readback](docs/contributions/retriever-29-merge-2026-12-07.json) binds all seven accepted files to the tested head: 642 historical local passes, 2 skips. Earlier failures remain retained; no physical qualification. |
| Sequential binary evidence | [N-SCORE](docs/experiments/results/sequential-confirmation-001/README.md): reverse test rejects 284/4096 exact null paths at alpha .05; corrected test rejects 4/4096 and passes 95 native tests. | [PR #5](https://github.com/dasnyder5/nscore/pull/5) merged; the correction remains upstream at the 23 November audit. Constructed six-pair IID Bernoulli(1/2) paths, not robot trials or a new statistical method. No runtime integration or measured savings. |
| Async client identity | [vla.cpp](docs/experiments/results/native-routing-001/README.md): distinct binary envelopes collide and replace another client's pending request. Length framing passes all five transport controls and preserves same-client replacement. | [Report on PR #34](https://github.com/VinRobotics/vla.cpp/pull/34#issuecomment-6210116834) retained. The PR merged, but the framing correction remains unadopted at the 23 November audit. Extracted native transport and unchanged queue; full server, inference and robot tasks unqualified. |

Nisayon's own [cost correction](docs/experiments/results/cost-retention-001/README.md)
also preserves a measured prefix when its parent measurement is missing, while
rejecting invalid ancestry or units. Fifteen controls improve from seven passes
to fifteen; the historical D05 outcome stays unchanged. The
[public delivery](docs/experiments/results/cost-publication-001/README.md) includes
explicit accounting status in text reports. Correct accounting still leaves
unmeasured labor, provider charges and maintenance unknown.

<a name="results"></a>

## What the experiments found

**The simpler stopping rule matched every finite Lift decision.**
[The 102 assignments](#when-eight-resets-agree) exposed false approvals
from incomplete dependency declarations. Adding a rate test withheld
78 decisions. [The separate rate comparison](#how-many-pairs-are-enough)
found that monitoring can change an otherwise forced early verdict.

**The conventional workflow reached the same decisions and ran faster.**
In the [fixed controller comparison](docs/experiments/results/succession-2026-12-13/README.md#fixed-stream-and-separate-live-run),
all four methods acquired 63 trials apiece. Each admitted the two useful
changes, rejected the two regressions and withheld the incomplete case.

| Fixed controller sequence | Trials | Wall time | CPU time |
|---|---:|---:|---:|
| Full native rerun | 63 | 0.672 s | 2.086 s |
| Conventional script | 63 | 0.585 s | 0.578 s |
| Existing SDK with an external decision script | 63 | 1.284 s | 1.257 s |
| Persistent campaign | 63 | 4.893 s | 4.787 s |

The persistent campaign rechecks earlier evidence before advancing the
accepted controller. In a separate live run it retained 64 attempts for
63 assignments, including the interrupted trial. These are single-machine
timings. Human effort and complete owner costs remain unknown.

**How much of that cost came from verifying the same work again?** I ran a
[second comparison](docs/experiments/results/verified-prefix-2026-12-14/README.md) with the same recovery, export and
review obligations in every arm. Each method ran once in every ordering
of the three methods. These medians belong to that comparison alone.

| Verification strategy | Trajectories scored per run, counting repeats | Wall time | Peak memory |
|---|---:|---:|---:|
| Replay on every open | 882 | 4.922 s | 110.2 MiB |
| Reuse within one call | 693 | 4.099 s | 107.4 MiB |
| Reuse across the campaign | 315 | 2.310 s | 116.3 MiB |

The session reduced median wall time by **53.1%**. It held more in memory.
The writer still read every committed byte, and the portable reviewer
recomputed the whole history. The earlier conventional script remains faster
in the recorded runs. It did not provide the same recovery guarantees.

Two earlier comparisons measured diagnostic procedures on different tasks.
Both retained failed, invalid, unsupported and unresolved assignments.

| Development comparison | Accepted A / B | Runs per arm | Trial time A / B |
|---|---:|---:|---:|
| [Scripted diagnostic procedures, ten incidents](docs/experiments/MATCHED_COMPARISON.md) | 6/10 / 6/10 | 569 | 881.95 s / 926.20 s |
| [Live model, three paired repetitions of one known incident](docs/experiments/BOUNDED_AGENT_COMPARISON.md) | 3/3 / 3/3 | 210 | 422.27 s / 435.16 s |

A is the competent conventional workflow; B has the same information and
opportunities plus Nisayon checks. In the scripted comparison B's extra checks
changed no decision. In the bounded model comparison both arms used
`gpt-6-astra`, medium reasoning, with equal budgets. B requested no optional
audit; both still used the common execution and mandatory confirmation service.
Three repetitions of one known incident are not three independent incidents.

Each accepted repair passed 32/32 fresh reference/candidate pairs. No false
acceptance was detected under the shared checker. D05 remains rejected under
the original absolute progress rule, D06 unsupported, D08 invalid and D10
unresolved. These are simulator development results, not evidence of physical
safety, general causal identification, unseen-fault performance or customer savings.

B measured about 5% and 3% more trial time in the respective schedules. These
times include nested execution and checking once; shared preparation and failed
development attempts are reported separately. Human effort, provider charges
and energy remain unknown. The [trace and cost analysis](docs/experiments/UNUSED_AUDIT.md)
explains why free diagnosis still cannot meet a 2× total-cost target with these
fixed confirmation schedules. A broader three-arm screen remains a proposal in
the [research plan](docs/RESEARCH_PLAN.md).

## Current evidence boundary

The [development panel](docs/reviews/verification-2026-12-15/README.md)
is exposed. Its separate reserve remains closed. The [paired study](docs/reviews/paired-2026-12-15/README.md)
uses specified probability models. Neither validates a physical reset
distribution or changes the task confirmation requirement. The
[external UR5 record](docs/reviews/decision-2026-12-15/EXTERNAL.md) lacks
the matched corrected placement needed to decide whether the robot met
its tolerance after recovery.

The [camera calibration study](experiments/camera_calibration01/README.md)
establishes numerical agreement, held-out image-fit differences and scale
ambiguity on its public sample corpus. It does not establish physical measurement
accuracy; every metric verdict remains unresolved without independent references.

The [Phase II physical and serving probes](experiments/edpi_phase2/README.md)
add mechanism and input-contract evidence, with their own retained failures.
Their task confirmation and owner-value gates are open. They do not extend the
A1, B2, LongWAM or Ricci outcomes below beyond those experiments' declared scope.

The A1 experiment asked whether an actively normalized policy could be
bound to a compatible task runtime and then evaluated without confusing training,
runtime, competence and repair claims. The bounded offline pilot completed all
100 assigned CPU optimizer updates. Its normalization reached the learner exactly,
its parameters changed, and its checkpoint state reloads within the measured cap.
That establishes a training operation, not a competent policy.

On 9 October, the isolated robosuite 1.5.1 runtime passed its declared compatibility
checks. The exact checkpoint then completed **1 of 10** development tasks against
the frozen **8 of 10** requirement. All episodes completed without an execution
failure. The checkpoint is rejected as the working reference for repair experiments
in this runtime. Producer mapping, recording and checkpoint-serialization failures
remain retained alongside their tested corrections; 1,106 software tests passed
at that qualification revision.
Full historical trajectory fidelity remains a separate limitation, and this
assessment is single-lane and non-independent. See the
[runtime execution record](docs/experiments/results/a1-runtime-001/README.md) and
[current handoff](docs/SESSION_HANDOFF.md).

A separate [policy-transfer experiment](docs/experiments/results/b2-semantic-transfer-001/README.md)
found a semantic change hidden by identical observation dimensions: robosuite
reversed the gripper/cube relative-position vector between versions. A correction
limited to the exact legacy checkpoint's input convention completed **9/10** fresh
paired conditions, versus **0/10** unchanged. All twenty episodes completed,
captured initial conditions matched, and weights stayed fixed. One condition
still failed. The result qualifies this corrected reference and a bounded repair;
it does not establish superior diagnosis or complete engineering cost. All
1,130 software tests passed at that revision. Execution and assessment remain single-lane.

The [portable evidence reader](docs/experiments/TRANSFER_EVIDENCE.md) recomputes
that paired result and checks the recorded network inputs from the sealed raw
packet. It runs without the simulator stack and makes no new task-success claim.

```mermaid
flowchart TB
    accTitle: Two policy experiments, two distinct outcomes
    accDescr: A1 trained a normalized pilot for 100 updates and qualified the runtime, but the checkpoint failed its competence gate at one success in ten. B2 used a separate frozen legacy policy, repaired a version-specific observation convention and confirmed nine successes in ten against zero unchanged. B2 does not repair A1 or establish generalization. Neither experiment establishes an owner-cost advantage.
    subgraph A["A1 · NORMALIZED PILOT"]
        A0["100 CPU updates<br/>checkpoint recovery verified"]:::record
        A1["Robosuite 1.5.1<br/>runtime checks pass"]:::record
        A2["Competence: 1 / 10<br/>required: 8 / 10<br/>reference rejected"]:::gate
        A0 --> A1 --> A2
    end
    subgraph B["B2 · LEGACY TRANSFER"]
        B0["Frozen legacy weights<br/>relative-vector convention changed"]:::record
        B1["Freeze input correction<br/>fresh paired closed-loop execution"]:::execution
        B2["Unchanged: 0 / 10<br/>corrected: 9 / 10<br/>one failure retained"]:::record
        B0 --> B1 --> B2
    end
    A2 -. "scope boundary" .-> G["Still open<br/>generalization · independent owner<br/>complete-cost advantage"]:::gate
    B2 -. "scope boundary" .-> G
    classDef execution fill:#14364b,stroke:#168aad,color:#ffffff,stroke-width:1.5px
    classDef record fill:#eef5f4,stroke:#2c7a7b,color:#123b3c,stroke-width:1.5px
    classDef gate fill:#fff3dd,stroke:#9c6a19,color:#533600,stroke-width:1.5px
```


The later [controller-target probe](docs/experiments/results/decision-case-001/README.md)
retained six executions across three exposed condition pairs. The observed
differences crossed no confirmation predicate and changed no repair decision.
Neither controller convention was selected. The report preserves the timing
of the corrected admission rule and the limits of this small negative result.

The [confirmation evidence adapter](docs/experiments/results/confirmation-engine-001/README.md)
makes the existing cost and outcome records usable for further analysis. It
retains all 26 assigned trials, including six that never reached confirmation,
and all 660 scheduled pairs. D05's executed prefixes and progress failure remain
visible. The adapter verifies the retained raw evidence, preserves measurements
in their original units and reports missing or invalid inputs explicitly. Its
read-only export changes no historical decision or confirmation stopping rule.

The [temporal software experiment](docs/experiments/results/temporal-integration-001/README.md)
accounts for all 230 role assignments and three separate interrupted prefixes.
The source-bound audit verifies complete owner coverage and identical events
and assessments on all 35 declared conventional/selected pairs. The reference
distinguishes activation context, individual sends, exact clock arithmetic and
the identity actually admitted to the queue. Contradictory clock declarations
remain unresolved in either order; a refused delivery cannot overwrite a queued
action's provenance. Both frozen usefulness criteria and later retrospective
readings remain explicit. No advantage over the conventional remedy is
established. The
[combined freshness check](docs/experiments/results/temporal-integration-001/COMBINED_DEADLINE.md)
preserves a fresh queued action when an overdue response arrives, then checks
age again at dispatch. Both comparators receive it and tie on all six exposed
controls. The [closeout record](docs/experiments/results/temporal-integration-001/CLOSEOUT.md)
retains the corrected readings, original failures, known costs and supported
scope. These software results do not establish robot task success.

The [external processor decision](docs/experiments/results/external-decision-001/README.md)
uses one public LeRobot report, pinned processor code and the retained SmolVLA
configuration/statistics bytes. The shipped files skip both required exact-key
transforms; suffix matching repairs only action and chooses among three datasets by
store order. An explicit override transforms state and action and preserves legitimate
visual identity, but its deployment binding remains unresolved because the retained
artifact has no dataset selector and the state statistics are only a reporter
transcription. All 18 arm executions agree with the separate reference and eight
controls pass. The A/B tie establishes no value advantage: A's outcomes are constants
on the same executor and witnesses used by B. No model, simulator or robot ran.

## How a correction earns acceptance

For a single diagnosed failure, freeze one correction before examining its
confirmation results. The [slider campaign](docs/ARCHITECTURE.md#a-persistent-requirement-across-changes)
adds a separate check across revisions. Every new proposal must still
satisfy the original limits.

```mermaid
flowchart TB
    accTitle: Fresh confirmation for one diagnosed correction
    accDescr: Reproduce the reference and regression, use diagnostic experiments to choose a correction, and freeze the candidate, scorer and acceptance rule. Fresh paired execution must supply valid evidence and task progress. Missing or invalid evidence remains unresolved, a failed obligation rejects the correction, and only a satisfied frozen contract supports scoped acceptance. Every path retains its outcome and cost.
    R["Reproduce<br/>working reference + regression"]:::execution
    R --> D["Diagnose<br/>discriminating experiments"]:::execution
    D --> F["Freeze<br/>candidate · scorer · acceptance rule"]:::contract
    F --> C["Confirm<br/>fresh reference / correction pairs"]:::execution
    C --> V{"Evidence valid<br/>and complete?"}:::contract
    V -- "no" --> U["Unresolved<br/>retain missing or invalid evidence"]:::gate
    V -- "yes" --> T{"Frozen task and<br/>progress obligations met?"}:::contract
    T -- "no" --> J["Reject correction<br/>retain the failure"]:::gate
    T -- "yes" --> A["Accept within scope<br/>retain the regression"]:::record
    D -. "cannot support a candidate" .-> U
    classDef contract fill:#e8f1f8,stroke:#496985,color:#13283b,stroke-width:1.5px
    classDef execution fill:#14364b,stroke:#168aad,color:#ffffff,stroke-width:1.5px
    classDef record fill:#eef5f4,stroke:#2c7a7b,color:#123b3c,stroke-width:1.5px
    classDef gate fill:#fff3dd,stroke:#9c6a19,color:#533600,stroke-width:1.5px
```


Changing an action requires recomputing its affected future state and
observations. Replaying observations from the old trajectory cannot establish
what the intervention would do. Nisayon therefore executes each supported
intervention in a new closed-loop run. The [slider campaign](examples/qualification/succession/README.md#use-the-library)
can resume between completed trials. If a process dies during a trial, that
start remains in the record and one whole retry is permitted. No trajectory
is spliced across the interruption.

The evaluator checks source and configuration identity, acquisition timing,
reset evidence, candidate scope, confirmation freshness and task progress.
Stopping the robot fails the progress obligation. A completed process, a valid
measurement and an accepted repair are distinct results. The
[contract](docs/evaluation/CONFIRMATION_OBLIGATION.md) and
[adversarial controls](docs/evaluation/CONTROLS.md) make those distinctions executable.

The finite probe tool remains separate from the closed-loop task path. An
experimental bridge now exercises native software checks. A declared choice
can be resolved while its cause remains uncertain, including a zero-probe case
when every supplied hypothesis has the same label. Neither case skips fresh
confirmation: the tool always reports `task_confirmation: not_assessed`.

## Reproduce

### Check the source and retained scores

Install Python 3.12, Git, [uv](https://docs.astral.sh/uv/) and
[ripgrep](https://github.com/BurntSushi/ripgrep#installation). Workspace search
uses the `rg` executable. On macOS, `brew install ripgrep` supplies it; on
Debian or Ubuntu, use `sudo apt-get install ripgrep`. In a new checkout, run:

```sh
uv sync --frozen
make check
uv run --frozen python -m nisayon.evaluation score \
  docs/experiments/results/development-ablation-001/comparison-ledger.json \
  --root docs/experiments/results/development-ablation-001
uv run --frozen python -m nisayon.evaluation score \
  docs/experiments/results/bounded-agent-comparison-001/comparison-ledger.json \
  --root docs/experiments/results/bounded-agent-comparison-001
```

Those commands re-score the retained compact evidence. They do not execute
physics or independently reconstruct every raw store. Exact historical source,
protocol identities and reproduction limits are in the [release notes](docs/RELEASE.md).
Keep retained experiment environments intact. In the existing research
workspace, use their direct executables or `UV_NO_SYNC=1`; do not synchronize
them to reproduce these examples.

To export the complete confirmation evidence and reproduce its cost partition
from the existing local raw stores, use a new output directory:

```sh
uv run --frozen nisayon run --label confirmation-evidence-export -- \
  python -m nisayon.engine.confirmation_view --out artifacts/confirmation-export
```

This command executes no simulator trajectories. It needs the original raw
stores and the pinned metadata commit `14e7805643dfe32252f2b46926512807d56c0035`
in the original research checkout; that private commit is not part of public Git
history. `--raw-base` specifies the raw-store location. A public clone alone
cannot regenerate this historical export.
The [adapter report](docs/experiments/results/confirmation-engine-001/README.md)
describes its pinned inputs, output manifest, deterministic pair iterator and
recovery checks. Statistical consumption is retrospective: the exposed records
do not establish the sampling assumptions of a new decision contract.

### Replay the fixed panel and paired tests

From a full public Git clone with Python 3.12 and uv, choose the check you
need. The first command checks the three statistical plots and the
[chart of nine Ricci attempts](docs/reviews/progress-2026-12-15/README.md#when-did-the-correction-reach-the-joints).
The second rebuilds the 15 forward comparisons. The two scripts reproduce the
research tables in separate temporary installations.

```sh
python3 docs/reviews/progress-2026-12-15/figures.py --check
uv run --frozen --no-editable python -m experiments.paired_inference.evidence
bash experiments/paired_inference/replicate.sh
bash experiments/fixed_weight/replicate.sh
```

The [paired replay](docs/prompts/n116-paired-inference.md) includes the
mathematical bounds and simulated paths. The [fixed-panel replay](docs/reviews/verification-2026-12-15/README.md#reproduce-the-tables)
also fetches a pinned AnyRank source unless a local clone is supplied.
Neither needs a policy checkpoint or access to reserved answers. Replaying
the recorded heights executes no new robot trajectories.

To check the later analytical limits separately, use the [integer
calculation and its second implementation](docs/reviews/paired-limits-2026-12-15/README.md#reproduce).
The limits apply to the specified observation model. They do not use
the reserved resets.

### Review receiver timing

```sh
uv run --frozen python -m examples.qualification.actuator_receipt.review
```

The [five archives](docs/experiments/results/actuator-receipt-2026-12-14/README.md)
separate measured process timing, imposed delays and regenerated
trajectories. Read `tasks` alongside `all_validations_on_time`.
The [comparison](examples/qualification/actuator_receipt/README.md)
also checks the installed repeat and how much timing history each
ambiguous receipt needed.

```sh
uv run --frozen python -m examples.qualification.actuator_receipt.review --outage
```

This checks the [blocked receiver](docs/experiments/results/actuator-receipt-2026-12-14/OUTAGE.md)
and its installed repeat. The `missed_edges` field distinguishes a
prepared fallback from the reply visible to the caller.

### Review actual simulated drive

```sh
uv run --frozen python -m examples.qualification.g1_latch.review
uv run --frozen python -m examples.qualification.g1_latch.measurement
```

The first command reconstructs four [G1 evidence packets](docs/experiments/results/g1-latch-2026-12-14/README.md)
without MuJoCo. Check the opposed outcomes at interval 333, the
differences in retry time and the two finer integrations. The second
enumerates which observations distinguish the permitted histories
when one reading is missing or wrong.

For the [observation comparison](docs/experiments/results/g1-observation-2026-12-14/README.md)
and the [installed six-record example](examples/qualification/g1_observation/README.md), run

```sh
uv run --frozen python -m examples.qualification.g1_observation.compare
uv run --frozen python -m nisayon.instrumentation.drive example drive-records
```

### Review command timing and controller memory

```sh
uv run --frozen python -m examples.qualification.command_delivery.review
uv run --frozen python -m examples.qualification.command_delivery.review --installed
uv run --frozen python -m examples.qualification.command_delivery.review --inertial
```

The first command checks all eight [evidence archives](docs/experiments/results/command-delivery-2026-12-14/README.md)
without the simulator. The next two check the 16 installed repeats and
48 simulations isolating the inertial update. Add `--full` for individual misses, timing costs
and touchdown coordinates. The [native instructions](examples/qualification/command_delivery/README.md#run-an-exposed-native-comparison)
include a two-trial smoke run and the full experiment.

For [Ricci's five policies](experiments/ricci_state/README.md), check the
measured histories and compare both figures with the retained records.

```sh
PYTHONPATH=src .venv/bin/python -m experiments.ricci_state.report
PYTHONPATH=src .venv/bin/python -m experiments.ricci_state.figures
```

The first check withholds the decision until [native replay](experiments/ricci_state/REPRODUCE.md#recompute-the-histories)
recomputes the plant and observations. The second checks the published
figures byte for byte.

For the [clock and scheduling comparisons](experiments/ricci_deadline/README.md),
verify the 25 retained runs and check the numerical witnesses.

```sh
PYTHONPATH=src .venv/bin/python -m experiments.ricci_deadline.check
```

[Native replay](experiments/ricci_deadline/REPRODUCE.md) also regenerates
the six exploratory trajectories and extracts the original constraints.

For the [numerical recovery comparison](experiments/ricci_recovery/README.md),
check the six objectives, the ankle figure and all 32 measured trials.

```sh
PYTHONPATH=src .venv/bin/python -m experiments.ricci_recovery.report
```

The [locked native replay](experiments/ricci_recovery/REPRODUCE.md)
also recomputes the solver decisions and motion. The separate
follow-up repeats the two falls with a single delayed reply.

For the [warning study](experiments/ricci_warning/README.md), check
the original histories, requests and nine measured attempts.

```sh
PYTHONPATH=src .venv/bin/python -m experiments.ricci_warning.report
```

The [native replay](experiments/ricci_warning/REPRODUCE.md) also
regenerates the motion after each intervention.

To [check the next release](experiments/ricci_schedule/REPRODUCE.md),
follow the queued sample at job 489 into the empty slot at 490.

```sh
PYTHONPATH=src .venv/bin/python -m experiments.ricci_schedule --trial 17 --tick 489
PYTHONPATH=src .venv/bin/python -m experiments.ricci_schedule --trial 17 --tick 490
```

To [check the driver comparison](experiments/ricci_receiver/REPRODUCE.md),
inspect the same release on two routes. Compare the command available
at 20 ms with the one the simulator eventually used.

```sh
PYTHONPATH=src .venv/bin/python -m experiments.ricci_receiver --trial 15 --tick 325
PYTHONPATH=src .venv/bin/python -m experiments.ricci_receiver --trial 17 --tick 325
```

For the [service study](experiments/ricci_service/REPRODUCE.md), compare
the two measured histories at the first changed command. Then check
the historical deadlines and the controlled comparisons.

```sh
PYTHONPATH=src .venv/bin/python -m experiments.ricci_service N126 0 --compare 1
PYTHONPATH=src .venv/bin/python -m experiments.ricci_service.verify
```

### Review the contact change

```sh
uv run --frozen python -m examples.qualification.contact_transition.review
```

This reads the [retained comparison](docs/experiments/results/contact-transition-2026-12-14/README.md)
with the base installation. Exit zero confirms that the decisions
recomputed. The last entry remains unresolved. Add `--full` to inspect
the station reference, numerical failures and costs. Use the
[separate locked environment](examples/qualification/contact_transition/README.md#run-the-native-path)
to execute new G1 trajectories.

### Review the controller sequence

From the source checkout, recompute the five recorded runs without MuJoCo
or the controller.

```sh
uv run --frozen python examples/qualification/succession/review.py
```

The live run reports a supported baseline, two supported changes, two
rejections, one unresolved change and a supported final confirmation.
A successful review means the recorded decisions agree with the evidence.
I also [replayed the recorded commands](docs/experiments/results/succession-2026-12-13/README.md#challenge-the-measurements-and-the-commit)
from reset in MuJoCo. All 787,495 available output values matched on that
machine. The five withheld values remained missing.

The [developer guide](examples/qualification/succession/README.md) also shows how to
run a new CPU campaign, resume a stage and export a review archive.
The [pair analysis](docs/experiments/results/succession-2026-12-13/PANELS.md#reproduce)
checks all 378 choices of conditions for each proposal.

To check the session comparison, read the same trajectories through both
evaluators and recompute the timing table from the retained measurements.

```sh
uv run --frozen python examples/qualification/succession/review_prefix.py
```

The [two histories](docs/experiments/results/verified-prefix-2026-12-14/README.md#two-valid-endings) have
separate checkpoints and their own review command.

### Distinguish a declared correction choice

This example needs only Python's standard library. From the prepared checkout,
choose a new output path:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -S \
  scripts/experiments/probe_decisions.py \
  --out artifacts/decision-probe-example.json
```

The output compares full identification, decision-labelled selection and a
competent conventional calculation on the same constructed inputs. It keeps
cause status, decision status and task confirmation separate. The
[record](docs/experiments/results/decision-probes-001/README.md) documents the
12-hypothesis/16-probe limit, strict error-bound separation and all 45 controls.
The example executes no policy, simulator or physical probe.

### Exercise a late response after reset

This small example runs six remedies on the same frozen software schedule and
applies the separate temporal reference. Use a fresh output directory:

```sh
uv run --frozen python -m nisayon.engine.temporal_experiment workflow \
  --suite docs/experiments/temporal-late-reset.example.json \
  --out artifacts/temporal-late-reset-example
```

The output separates process completion, retained evidence, temporal predicates
and software dispatch coverage. Robot task outcome remains unmeasured. The
[interface](docs/experiments/TEMPORAL_INTERFACE.md) documents complete and
interrupted inspection and the exact historical source reproduction.

### Run five simulator trajectories

The example executes two references, a sign regression, a correction and action
suppression on a known condition. Install the optional stack in a separate new
environment, and use a new output directory:

```sh
uv sync --frozen --extra simulation
uv run --frozen python -m nisayon.engine.first_case \
  --output artifacts/release-example --assets artifacts/assets --explore-only
uv run --frozen python -m nisayon.engine.integrate \
  --bundle artifacts/release-example/bundle.json \
  --artifact-root artifacts/release-example \
  --output artifacts/release-example-evaluation
```

The adapter downloads the pinned policy once, verifies its SHA-256, and reuses
it. Read the [asset identity and upstream terms](docs/experiments/ASSETS.md)
before obtaining the checkpoint; weights and training data are not distributed
here. The measured stack is Python 3.12.13, robomimic 0.3.0, robosuite 1.4.1,
MuJoCo 3.2.7, Torch 2.5.1 and NumPy 1.26.4 on macOS arm64. Other environments
need qualification. This adapter does not reproduce the original model-zoo study.

The small example should reproduce task completion for reference and correction,
failure for regression and suppression, and rejection of deliberately invalid
replay. Its correction stays **unresolved for acceptance** because exploration
does not supply fresh confirmation. It cannot replace the retained scored result.
The [first joint experiment](docs/experiments/LIFT_PROTOCOL_V3.md) documents the
larger, already completed fresh confirmation; its spent seeds must not be reused
as new confirmation.

## What would justify the next experiment

**The nearest missing observation is a placement after a real change.** The UR5
records give the position before compensation. A [matched tracker observation](docs/reviews/decision-2026-12-15/EXTERNAL.md#smallest-request-to-the-record-owner)
after compensation could show that the robot missed its tolerance, or
identify what still has to be measured. Record the actual revision, frame,
error bound, reset, recovery and next placement through the required hold.
A single match can expose a defect. For a continuous hold, [even
a perfect additional reading can leave two answers](docs/reviews/paired-states-2026-12-15/HOLD.md).
Record the decision before seeing the reading. Confirmation and an
independent owner comparison still need their own evidence.

**Can the recorder settle the question?** In an [80 ms example](docs/reviews/hold-2026-12-15/README.md),
four readings of 32 fit both a compliant peak of 30 and a violation
of 55. Even a perfect sensor would leave the first 21 ms unobserved.
The hold reader checks a proposed schedule before collection and
bounds the peak afterwards, including missing readings and uncertainty
about when each sample was acquired.

The [N117 check](docs/reviews/paired-states-2026-12-15/README.md) found
that two complete simulated traces could have incompatible starts.
The new screen caught all ten damaged controls and kept both intact
examples. A coordinated edit still required the original trace to detect.
The full evaluator's decisions were unchanged.

For the G1, the [remaining time](docs/experiments/results/command-delivery-2026-12-14/README.md#same-torques-different-next-action)
after one late job covered the filter update once and fell short on a repeat.
The [receiver study](docs/experiments/results/actuator-receipt-2026-12-14/README.md)
locates another limit. I would measure capture, dispatch, validation,
latch and return on the target. The [local outage](docs/experiments/results/actuator-receipt-2026-12-14/OUTAGE.md)
kept sensing available. The next test needs an independently observed
input and actuator latch while the sender cannot make progress.
The [drive comparison](docs/experiments/results/g1-latch-2026-12-14/README.md)
adds a measurement requirement. Where the actuator can lose part of a
hold, establish how the record distinguishes that loss from a command
that remained in memory.

The [session comparison](docs/experiments/results/verified-prefix-2026-12-14/README.md) reduced
repeated computation on one machine. The remaining question is whether
that matters in someone else’s workflow. I would measure how often a real
campaign changes processes, how much time goes into execution and recovery,
and how much a reviewer spends reconstructing the decision. A restart
requires one full replay while preserving every recorded obligation.

The scripted comparison exposed a fixed selector that already knew its remedy.
Replacing it with a live model gave both arms a more direct procedure, but the
optional audit still changed no decision. That is a sharper account of the
limitation, with the original negative results preserved.

Another comparison needs an ambiguous engineering decision that ordinary
telemetry cannot already resolve equally cheaply, and enough avoidable work
for the extra experiment to earn its cost. The
[trace analysis](docs/experiments/UNUSED_AUDIT.md) sets out that requirement.
Repeating the same known repair would add runs without answering it.

Confirmation accounts for about 81–88% of measured diagnosis-plus-confirmation
time in the retained comparisons. The later N-SCORE investigation therefore
qualified a released stopping method before considering integration. Changing
the confirmation schedule could change those conditional cost ceilings; it
requires a prospective protocol at matched quality and error control. A passing
software screen alone establishes neither task reliability nor a cost saving.

The [current owner procedure](docs/OWNER_COMPARISON.md) prioritizes a live
integration decision with substantial setup, adaptation or review work. It
preserves the [current research decision](docs/FRONTIER_REVIEW_2026-11-09.md): experiments
must be able to alter a real correction choice. The finite
probe module makes that distinction explicit, under supplied model and label
premises. Its next useful test is an independently owned incident with a live
choice, followed by a separate untouched reuse case. Charge preparation and
adaptation to that reuse; a useful first correction alone cannot establish a
repeatable advantage.

## Read and contribute

| To inspect | Start here |
|---|---|
| Measurements, failures and corrections | [Experiment records](docs/experiments/README.md) |
| Current execution boundary and exact restart gate | [Session handoff](docs/SESSION_HANDOFF.md) |
| Implemented boundaries and proposed extensions | [Architecture](docs/ARCHITECTURE.md) |
| Installation, tests and command records | [Development](docs/DEVELOPMENT.md) |
| Exact historical sources and reproduction limits | [Research release](docs/RELEASE.md) |
| A concrete defect or contribution | [Contribution guide](CONTRIBUTING.md) |

Reports preserve the state known when they were written. The release notes
identify subsequent corrections; the original records remain available.

Licensed under [Apache-2.0](LICENSE). Copyright 2026 Daniel Wahnich.
[Licensing scope and third-party assets](docs/LICENSING.md) distinguish the
released source from separately obtained dependencies and policy weights.

We let experiments overturn our explanations. We preserve failures and
uncertainty. We accept an improvement only when fresh, valid tests support it.

*Nisayon — ניסיון — experience; an attempt. Built by Daniel Wahnich.*
