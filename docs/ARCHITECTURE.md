# Architecture

## How a recipient checks a packet

The [installed review API](../src/nisayon/review/__init__.py) captures
the file once. A bounded hint selects a known schema. The existing
transport then checks the whole captured archive against that schema
and the member index. Only a fixed local reader can interpret the data.

```mermaid
flowchart TD
    A["Received packet"] --> B["Check the captured bytes and member index"]
    B -->|Identify| C["Show format, scope and requirements"]
    B -->|Review| D{"External digest and required inputs match?"}
    D -->|No| E["Explain the missing evidence or incompatibility"]
    D -->|Yes| F["Run the installed reader on the captured copy"]
    F --> G["Recompute the bounded result"]
    G --> H["Return the decision or retain the disagreement"]
```

A campaign requires its external checkpoint. Linked Lift archives
require the earlier files identified by their receipts. The checker
reconstructs a check execution only under its recorded implementation.
The [compatibility exercise](reviews/sdk-discovery-2026-12-14/README.md)
keeps these requirements distinct from integrity, task success and
deployment acceptance.

## Which changes preserve a closed-loop path?

The [Lift sender](../src/nisayon/engine/action_regions.py) computes
one interval of thresholds per observed sequence. It sends on reset
and after each hold. Otherwise it compares the new seven-component
proposal with the last vector the receiver received. A repeated
input still advances the controller, simulator and recurrent policy.

The [primary reader](../src/nisayon/engine/lift_regions.py) reconstructs
thresholds and task outcomes from the rows. It checks common prefixes
and direct endpoint trajectories. The [interval check](../src/nisayon/engine/threshold_cover.py)
verifies coverage and a lower bound on the number of retained paths
required. The [recipient](../src/nisayon/engine/lift_conflict.py)
checks a conflict without rerunning the optimizer. The
[three-reset figure](experiments/results/lift-threshold-2026-12-14/conflict.svg)
shows which obligation rules out each part of the range.

A separate [observation calculation](experiments/results/lift-threshold-2026-12-14/ORDER.md)
uses these intervals to ask which setting could work for every reset
consistent with one reading. Historical paths guide the acquisition.
A [direct reader](../examples/qualification/lift_threshold/decision.py)
checks both sides of the boundary on new control and intervention
trajectories under one installation. It needs no historical label.

This inference requires a deterministic reset, identical exogenous
inputs and no other effect of the parameter. Beyond the first changed
send the [native adapter](../examples/qualification/lift_threshold/native.py)
recomputes the future from reset. This offline path leaves deployment
unresolved.

The [two-panel reader](../src/nisayon/engine/lift_panels.py) checks
a prospective assignment, rebuilds the [finite policy](../src/nisayon/engine/reading_policy.py)
from the first panel and verifies its first-command choice against
a separately executed direct path on the second. The [quota reader](../src/nisayon/engine/lift_budget.py)
requires the same second-panel resets and charges every repetition.
Two disjoint conflicts independently check the minimum number of
violations under a bounded error on one copied value. The argument
depends on the [specific feasible settings](experiments/results/lift-sender-2026-12-14/README.md).

## Receipt and the next available release

The [two-process G1 route](../examples/qualification/actuator_receipt/README.md)
measures from a latched input in software. The controller sends an
observation identity and the data needed for temporary continuation.
A separate local process prepares that continuation and checks the
command. It returns the release identity, command digest and timestamps.
The simulator uses these durations to schedule commands on its own
20 ms grid. It does not run in lockstep with wall time.

```mermaid
sequenceDiagram
    accTitle: A timely receipt can leave the sender busy
    accDescr: The receiver prepares a temporary torque while the controller computes. It binds and checks the command. Validation can finish before the command deadline while the reply arrives after it. A synchronous sender still loses its next release.
    participant S as Sender
    participant R as Receiver
    participant W as Simulation
    S->>R: Release k · sample and fallback inputs
    par Compute
        S->>S: Estimate, solve and guard
    and Prepare
        R->>R: Compute temporary torque
    end
    S->>R: Bound proposal for k
    R->>R: Validate bytes and record time
    R-->>S: Return matching receipt
    Note over S,R: Sender stays occupied through reply
    S->>W: Apply the declared timing rule
    alt Eligible at the edge
        W->>W: Latch torque and fixture decision
    else Late, refused or busy
        W->>W: Use temporary torque and count refusal
    end
    W->>W: Integrate and sample again, or end at the limit
```

The receiver rule checks validation time. The conservative alternative
requires a checked reply too. Both skip releases the sender cannot
start. In the [matched runs](experiments/results/actuator-receipt-2026-12-14/WORKLOAD.md)
only service durations transfer. The simulator recomputes motion,
observations, policy state and decisions.

[review_receipts](../src/nisayon/engine/actuator_receipt.py) reconstructs
time intervals under a declared clock relation. An interval crossing
the deadline remains unresolved. Later evidence can narrow an earlier
interval for review. Neither that reconstruction nor a matching digest
establishes motor application. The [reader](../examples/qualification/actuator_receipt/audit.py)
checks release order, inputs, response identity, occupied slots and
the original task obligations. The previous command archives retain
their original policy-return clock.

## Which input reaches the fallback?

In the [outage run](experiments/results/actuator-receipt-2026-12-14/OUTAGE.md)
the sensor driver and the last admitted torque stayed available.
I held the proposal for release 529. The serial receiver waited for
it before it could read the next input. Two paths could still read the
new velocity. Each used the same bounded rule as the original supervisor.

```mermaid
sequenceDiagram
    accTitle: Three fallback opportunities during a missing proposal
    accDescr: The driver prepares a fallback inline at releases 529, 530 and 531. A separate receiver sees all three inputs. The serial receiver prepares only 529 in time. It waits for the withheld proposal before seeing 530 and 531.
    participant S as Input driver
    participant R as Serial receiver
    participant B as Separate receiver
    S->>S: Compute inline for 529
    S->>R: 529 · velocity and last torque
    R->>R: Prepare fallback for 529
    S->>B: Same input
    B-->>S: Fallback for 529
    Note over S,R: Proposal withheld beyond all three edges
    loop 530 and 531
        S->>S: Compute inline with new velocity
        S->>B: New velocity and last torque
        B-->>S: Current fallback
        Note over R: Waiting for 529
    end
    S->>R: Deliver withheld proposal
    R-->>S: Return receipt for 529
    S->>R: Drain queued inputs in order
    Note over S,R: Both later preparations missed their edges
```

For this comparison, the driver computes inline at every release,
including 529. The [reader](../examples/qualification/actuator_receipt/availability.py)
charges late sensor arrival against the original edge. The command
returned to the simulation always comes from the original supervisor.
The measured paths are checked for availability and agreement. The
third refusal ends the episode. A process that also loses sensor access
would need separate evidence.

## Which command was ready on the measured clock?

The [N126 reader](../experiments/ricci_service/README.md) reconstructs
a release from the original study and job identity. An issued command
at release k can first affect simulated drive at k + 1 and the delivered
sensor packet at k + 2. At the last release there may be no later
latch. The shadow assessment has no write path to the historical choice.

```mermaid
flowchart LR
    accTitle: Two candidates and one recorded choice
    accDescr: A sensor feeds the driver and the worker. Each candidate has a separate deadline check. The shadow view can report no qualified command. Only the historical choice reaches the recorded latch and drive.
    S["Delivered sample k"] --> D["Driver fallback"]
    S --> W["Worker and guard"]
    W --> R["Receiver validation"]
    D --> H["Historical selection k"]
    R --> H
    D -.-> B["Fallback time bounds and encoder validity"]
    R -.-> V["Validation time and worker vote"]
    B --> Q["Read-only eligibility"]
    V --> Q
    H --> L["Simulated latch and drive k + 1"]
    L --> O["Delivered sample k + 2"]
```

Keep host timestamps for receipt, acknowledgement, availability,
selection and latch. Sensor timestamps are on the simulation clock.
An interval straddling the deadline leaves readiness unknown. The
[invalid encoder test](../experiments/ricci_service/evidence/encoder.json)
shows why even timely computation needs a valid input. The alternative
decision can withhold qualification. The physical response in that
case remains unspecified.

## When is the next sample available?

[N128](../experiments/ricci_schedule/README.md) follows the path
from one release to the next. A selection on the current job and a
fresh input for its successor are separate prerequisites. Solid arrows
show the sequence of operations. Dashed arrows show the flow of data.

```mermaid
flowchart TB
    start["Job j · latch prior input and retrieve observation"]
    start --> source["Release observation to driver<br/>and direct backup path"]
    source --> publish["Publish available commands<br/>under the port lock"]
    start --> capture["Advance plant to substep 8<br/>Queue sample for job j + 1"]
    capture --> finish["Finish integration and wait<br/>for the absolute edge"]
    finish --> seal["Acquire lock and seal port"]
    publish -. if present .-> seal
    seal -->|Qualified| choose["Select worker or backup"]
    seal -->|Empty| loss["Record loss and wait<br/>for diagnostic backup"]
    choose --> check["Check guard and task"]
    loss --> check
    check -->|Continue| next["Job j + 1 · latch input<br/>and retrieve observation"]
    check -->|Stop| stop["No next latch"]
    capture -. queued sample .-> next
    next --> command["Release input for next command"]
```

The receiver closes even when neither candidate has arrived. A late
backup lets the simulator continue after losing coverage. The next
sample can already be queued while the main thread is still integrating
or waiting. Moving the seal alone leaves the read on that same
thread. [Inspect the timestamps](../experiments/ricci_schedule/REPRODUCE.md)
and [all starts](../experiments/ricci_schedule/MEASUREMENTS.md).
The simulated latch has no measured device counterpart.

## Can the receiver act while the observation driver is late?

The [N127 comparison](../experiments/ricci_receiver/README.md) changes
how the fallback gets one velocity sample. All three routes use the
same command law, one serial OSQP worker and the same 20 ms edge. One
route runs per attempt. The source shares a process with the receiver
and simulated plant. The driver and worker have separate processes.

```mermaid
flowchart TB
    plant["G1 simulation<br/>Prior command latched"] --> sample["Current observation<br/>4 ms simulated sensor delay"]
    sample --> driver["Observation driver"]
    driver --> worker["Worker A<br/>Estimate, solve, guard"]
    driver --> inline["Inline<br/>Driver sends torque"]
    driver --> relay["Relay<br/>Receiver uses returned sample"]
    sample --> direct["Direct<br/>Receiver uses source sample"]
    inline --> backup["One backup candidate"]
    relay --> backup
    direct --> backup
    worker --> guard["Validate response and job"]
    guard --> port{"Available by 20 ms?"}
    backup --> port
    port -->|Worker first, then backup| input["Next simulated input"]
    port -->|Neither| empty["Empty slot<br/>Service misses deadline"]
    empty -.-> diagnostic["Wait for backup<br/>Continue simulation only"]
    diagnostic -.-> input
    input --> next["Advance one interval<br/>Recompute physics and sensors"]
```

The port records a complete, checked candidate under a lock. Closing
the slot can happen after the edge. A candidate published late cannot
change that decision. The original digest receipt still closes the
worker job. A late computation can update its numerical memory. A job
that never starts leaves that update absent.

The [interval reader](../experiments/ricci_receiver/reader.py) keeps
the qualified command, simulated continuation and later latch distinct.
Joint success requires a command at all 800 edges and completion through
withdrawal and inspection. No physical latch or motor torque is observed.

## From the held command to the simulated drive

The [actuation adapter](../examples/qualification/g1_latch/README.md)
checks one G1 transmission. The controller sees the normal sensor stream.
The fault assignment reaches only the simulator. I can therefore compare
a request, the torque that actually entered integration and the next
observation on their own clocks.

```mermaid
flowchart TB
    accTitle: From a held command to an observed drive history
    accDescr: The command and the hidden loss pattern enter MuJoCo separately. Future sensing comes from the new state. A reader checks the ordered force history and the task from retained measurements. Partial observations may still admit conflicting outcomes.
    C["Held command<br/>29 requested torques"] --> M
    D["Loss schedule<br/>hidden from the controller"] --> M
    M["MuJoCo integration<br/>Local refinement at 333"] --> S["New state and next observation"]
    S --> P["Policy at the next release"]
    M --> F["Ordered joint drive<br/>with step times"]
    S --> T["Task signals<br/>through parking and inspection"]
    M --> B["Force balance<br/>same dynamics and timebase"]
    F --> R["Applied effort at observed times"]
    B --> R
    K["Shared clock markers<br/>rate bound and jitter"] --> W
    R --> W["Keep every joint alignment<br/>and compatible binary history"]
    T --> E["Recompute obligations"]
    W --> A["Match to labels in the same task context"]
    E --> A
    A --> Q["All agree, mixed or missing labels,<br/>or no compatible history"]
```

The [reader](../examples/qualification/g1_latch/review.py) binds
each run to the preceding command history, the task and the assigned
service trace. It checks the smaller integrations in the resolution
comparison individually. For incomplete observations,
[review_actuation](../src/nisayon/engine/actuation.py) retains every
compatible binary history. The caller must establish which outcome
table applies. No result from one numerical resolution supplies a
missing label at another.

The [observation reader](../src/nisayon/instrumentation/drive.py) binds
the raw capture, time grid, reference motor and label table before
checking one affine clock for the whole hold. Calibration supplies
the feasible clock region. Each possible assignment of readings to
slots restricts that same region. A task verdict needs a nonempty
set of compatible histories, all with applicable labels that agree.
The [comparison](experiments/results/g1-observation-2026-12-14/README.md)
checks those assignments by a separate sweep. Its second signal
shares the simulator's model and timebase with direct drive.

## A command has a deadline and an observation has a history

The [G1 experiment](../examples/qualification/command_delivery/README.md)
separates the state of the computing worker from the state of the
actuator supervisor. A command from release k can first affect the
next interval. At that edge the supervisor can still veto it. The
worker may remember processing a sample whose output never arrived.

```mermaid
flowchart TB
    accTitle: G1 observation and command delivery
    accDescr: A sensor reading can enter a free worker, wait for a partial slot or be skipped. The worker can retain observation state even when its command is discarded. Only a timely approved command can update accepted torque and release a fixture. A third refusal ends the simulation.
    R["Latch the observation<br/>Keep its original deadline"]:::contract --> Q{"Time to start<br/>under this rule?"}:::contract
    Q -->|Yes| W["Update estimate and phase<br/>Propose a command"]:::execution
    W --> M["Keep the worker update<br/>even if the output is late"]:::record
    W --> D{"On time and<br/>approved?"}:::contract
    D -->|Yes| A["Accept new torque<br/>Check fixture release"]:::execution
    D -->|No| F["Use local continuation<br/>Count a refusal"]:::gate
    Q -->|No| F
    A --> I["Integrate the next interval<br/>Measure the new state"]:::record
    F --> I
    I --> T{"Third refusal<br/>or fall?"}:::contract
    T -->|Yes| X["End and retain<br/>the observed prefix"]:::gate
    T -->|No| N["Continue or score<br/>the full horizon"]:::record
    classDef contract fill:#e8f1f8,stroke:#496985,color:#13283b,stroke-width:1.5px
    classDef execution fill:#14364b,stroke:#168aad,color:#ffffff,stroke-width:1.5px
    classDef record fill:#eef5f4,stroke:#2c7a7b,color:#123b3c,stroke-width:1.5px
    classDef gate fill:#fff3dd,stroke:#9c6a19,color:#533600,stroke-width:1.5px
```

[CommandClock](../src/nisayon/engine/command_delivery.py) skips a
release when the worker is occupied. [PendingClock](../src/nisayon/engine/pending_delivery.py)
can keep a single input for the remainder of its interval. Both consume
integer nanoseconds and return a disposition with the next state.
Their readers reconstruct absolute start and finish times. Neither
clock supplies a physical supervisor or grants permission to actuate.

The [G1 reader](../examples/qualification/command_delivery/audit.py)
checks numerical eligibility, discarded results, refusal counts,
actual torque history, fixture release and task predicates against
retained observations. The [follow-up](../examples/qualification/command_delivery/state_review.py)
checks interventions on the solver point, contact filter and landing
reference. In those diagnostic arms a skipped command can leave time
for observation processing alone. That cost is compared with time
remaining separately. The [results](experiments/results/command-delivery-2026-12-14/README.md)
keep the timing decision distinct from a simulated completion.

The [inertial reader](../examples/qualification/command_delivery/propagation_review.py)
checks the intermediate prediction before any foot correction. It
recomputes position, velocity and orientation from the prior estimate
and the assigned inertial sample. A separate calculation charges the
update against the next release. When the same worker runs past that
release after two refusals, strict skip forces a third refusal.
[The installed repeat](experiments/results/command-delivery-2026-12-14/AUDIT.md)
crossed this boundary. The simulation kept its imposed schedule.

## Contact change and the next operation

A trial can leave a robot in a state the last accepted recipe does not
describe. The [G1 workflow](../examples/qualification/contact_transition/README.md) keeps
the accepted development receipt, last observed simulation state and final
confirmation separate. It makes no inference about a hardware installation.

```mermaid
flowchart TB
    accTitle: G1 evidence and admission after a contact change
    accDescr: A proposal names the accepted parent and checkpoint. Commissioning can leave the installation unknown. A complete trial carries state through the tray task, parking and approach. The reader checks measured signals and updates the accepted development receipt separately from the last observed state.
    F["Freeze task and reference<br/>Reserve resets and support"]:::contract --> P["Bind the parent, contact<br/>and controller"]:::execution
    P --> I{"Commissioning<br/>evidence usable?"}:::contract
    I -->|No| X["Record the interruption<br/>or missing evidence"]:::gate
    I -->|Yes| T["Start a new trial<br/>Lift, step and release"]:::execution
    T --> K["Carry state through parking<br/>and inspection"]:::execution
    T -->|Trial cut short| X
    K --> V["Read signals and costs<br/>Check each obligation"]:::record
    X --> V
    V --> H["Development parent<br/>Advance only on support"]:::contract
    V --> O["Last observation<br/>Retain known limits"]:::contract
    H --> C["Separate confirmation<br/>on reserved conditions"]:::record
    classDef contract fill:#e8f1f8,stroke:#496985,color:#13283b,stroke-width:1.5px
    classDef execution fill:#14364b,stroke:#168aad,color:#ffffff,stroke-width:1.5px
    classDef record fill:#eef5f4,stroke:#2c7a7b,color:#123b3c,stroke-width:1.5px
    classDef gate fill:#fff3dd,stroke:#9c6a19,color:#533600,stroke-width:1.5px
```

The [writer](../src/nisayon/engine/contact_transition.py) uses the existing
local writer lock, exclusive receipt publication, condition reservations
and bundle format. The decision receipt itself advances development.
The [reader](../src/nisayon/engine/contact_review.py) checks membership,
ancestry, required cells and the outside checkpoint. Its
[task rule](../src/nisayon/engine/contact_rules.py) consumes sampled
world quantities. It checks both contact coefficients and timing.
The [adapter](../examples/qualification/contact_transition/native.py) verifies
the original G1 sources and asset manifest. A full trial carries the policy,
controller, pending command, plant state and sensor queue across the two
service operations. The camera and fixture alternatives are modeled
assumptions in a separate reference study.

Evidence reuse is limited to a screen with identical declared simulator
inputs and a complete development trace. Each live change executes all
four combinations. An old-controller failure on a new contact is a
diagnostic cell. The candidate must satisfy the absolute requirements
and improve on the admitted pair. A numerical refusal can leave a suffix
unknown. A producer exception marks the slot invalid. A worker lost
after a durable start permits one new whole attempt. A later installation
attempt cannot restore a previous physical state by changing a pointer.

The [station policy](../src/nisayon/engine/contact_reference.py) uses a
finite interval for each available command and a bounded reading error.
It either returns an observation-based dispatch, a constant command
where the ambiguity is irrelevant, or a witness to failed coverage.
The [comparison](experiments/results/contact-transition-2026-12-14/README.md)
tests transfer of a frozen decision and independently checks interval
coverage. This protocol is specific to a noncontact height request.
A new plant, task quantity or protected evaluator needs a new assessment.
The slider and historical G1 records keep their original meanings.

## A persistent requirement across changes

The [slider campaign](../examples/qualification/succession/README.md) keeps two references.
The **original controller** sets the peak speed limit for the entire campaign.
The **accepted controller** sets the error the next proposal has to improve.
The writer reruns both alongside the proposal on every assigned reset. Each
run starts with a new model and state. A changed command changes the next
state and therefore the next observation.

The campaign also keeps two positions in a single history. The checkpoint
identifies the latest committed record, including an interrupted attempt or
a rejection. The accepted parent identifies the last verified promotion.
A later proposal must name both. The writer checks them while holding the
local lock. A stale proposal has to be assessed against the current state.

```mermaid
flowchart TB
    accTitle: How the slider campaign records a trial and advances a controller
    accDescr: The writer checks the latest checkpoint and accepted parent. It records each attempt before execution. A lost start consumes an attempt and permits one full retry. The verifier reads all committed evidence. Only a supported baseline or proposal advances the accepted parent. Every decision stays in the history.
    R["Freeze requirements<br/>Reserve reset panels"]:::contract --> F["Bind proposal, parent<br/>and checkpoint"]:::execution
    F --> S["Record each trial start"]:::record
    S --> T["Reset and run<br/>500 simulation steps"]:::execution
    T -->|Returned| D["Record measurements<br/>or observed failure"]:::record
    T -->|Worker lost| U["Keep the unknown attempt"]:::gate
    U -->|First loss| S
    U -->|Second loss| N["Finish the assignment"]:::contract
    D --> N
    N -->|More assigned trials| S
    N -->|Stage complete| V["Recompute the decision<br/>from committed records"]:::execution
    V --> C["Commit the decision<br/>under the writer lock"]:::record
    C --> H["Supported promotion<br/>Advance the parent"]:::record
    C --> K["All other outcomes<br/>Keep the parent"]:::contract
    classDef contract fill:#e8f1f8,stroke:#496985,color:#13283b,stroke-width:1.5px
    classDef execution fill:#14364b,stroke:#168aad,color:#ffffff,stroke-width:1.5px
    classDef record fill:#eef5f4,stroke:#2c7a7b,color:#123b3c,stroke-width:1.5px
    classDef gate fill:#fff3dd,stroke:#9c6a19,color:#533600,stroke-width:1.5px
```

The [promotion receipt](../src/nisayon/engine/succession.py) is the update.
There is no separate pointer to repair. In the [process interruption tests](experiments/results/succession-2026-12-13/controls/commit_boundary.json),
killing the writer just before it published that receipt left the old parent
in place. Killing it just after publication left the new parent visible with
its justification. Both recoveries kept all 12 completed results and required
zero additional trials. A loss *during* a trial instead consumes an attempt.
The writer never resumes from a partial simulator state.

The [recorded run](experiments/results/succession-2026-12-13/README.md)
shows why the two positions matter. Final confirmation uses the last accepted
controller, its predecessor and the original on a separately reserved panel.
It reports a verdict without promoting the same controller twice.

| Event | Latest decision | Accepted controller |
|---|---|---|
| Establish the original | Baseline restored on every reset | Original |
| Change 1 | Supported on every reset | Change 1 |
| Change 2 | Supported after one interrupted attempt and a whole retry | Change 2 |
| Proposal 3 | Rejected on peak speed against the original | Change 2 |
| Proposal 4 | Rejected on peak speed and overshoot | Change 2 |
| Proposal 5 | Unresolved because a final position is missing | Change 2 |
| Final confirmation | Supported against the original and change 1 on a reserved panel | Change 2 |

The [portable reader](../src/nisayon/engine/succession_review.py) checks
the assignments, held commands, force balance and state updates, then
reconstructs each decision and promotion. Retain the expected checkpoint
outside the archive. A local history cannot reveal an entirely hidden
campaign. The [optional MuJoCo replay](../examples/qualification/succession/replay_physics.py)
tests a separate premise by rebuilding the declared model and driving it
with the recorded commands. It leaves missing observations unknown.
Both checks depend on the declared simulator and honest capture. The
software SDK continues to assess software obligations separately.

## What a session can reuse

The [writer](../src/nisayon/engine/succession.py) accepts a directory or
a `CampaignSession` bound to one directory. Both use the same lock for
enrollment and execution. The session holds one private, verified sequence
of file names and bytes and the state derived from it. A recheck starts by
reading every numbered receipt, including rejected and interrupted work.

```mermaid
flowchart TB
    accTitle: Verify the history before reusing earlier work
    accDescr: Every open reads all receipts. A session with matching bytes rechecks the contract and processes later receipts. A cold or changed history receives full replay. Writes check the bound runtime and expected history. Export always replays the whole store and verifies the archive.
    A["Hold the writer lock<br/>Read every receipt"]:::record --> B{"Same process and<br/>identical earlier bytes?"}:::contract
    B -->|Yes| C["Recheck the root<br/>Process every new receipt"]:::execution
    B -->|No or plain path| D["Replay the full history"]:::execution
    C --> E["Check writer bindings<br/>and required history"]:::contract
    D --> E
    E -->|Match| F["Continue the write"]:::record
    E -->|Mismatch| G["Refuse the write"]:::gate
    classDef contract fill:#e8f1f8,stroke:#496985,color:#13283b,stroke-width:1.5px
    classDef execution fill:#14364b,stroke:#168aad,color:#ffffff,stroke-width:1.5px
    classDef record fill:#eef5f4,stroke:#2c7a7b,color:#123b3c,stroke-width:1.5px
    classDef gate fill:#fff3dd,stroke:#9c6a19,color:#533600,stroke-width:1.5px
```

For a deterministic reader, processing an unchanged prefix and then the
remaining records gives the same state as processing the whole sequence.
The session rechecks the first record against current requirements and
reader dependencies. Each new record passes the same canonical encoding
and transition checks. A bad suffix never replaces the verified state.
A private copy separates returned results from later decisions. The writer
reads committed results again before promotion. Export always replays the
complete store and verifies the ZIP before publication.

A cold process starts over. Sending a handle to another process transfers
only the path. A shorter or different valid history can still be read.
Supply an external checkpoint to detect a rollback or a switch to a
[second valid history](experiments/results/verified-prefix-2026-12-14/README.md#two-valid-endings).
The accepted parent alone cannot do that. This assumes a stable evaluator
in a trusted process and cooperating local writers. The session still
uses memory and file reads proportional to the committed history.

## Earlier inspection and review

The [13 December review](engineering/ENGINE_REVIEW_2026-12-13.md#architecture-decision)
proposed one replaceable statistical evidence provider. The subsequent
[inspection example](../examples/qualification/sequential_audit/README.md)
implements that proposal through declared checks. A conventional implementation
matched its decisions and label count. The production kernel remains unchanged.
The [installed SDK and CLI check](reviews/sdk-cli-publication-2026-12-13/README.md)
covers the Python interface, two console commands and the distinction between
malformed input and a rejected change.

The [contribution memory interface](CONTRIBUTION_MEMORY.md) now prepares bounded,
source-bound procedure candidates for the existing engagement investigator.
Historical technical outcomes, adoption and owner benefit remain separate.
This extends retained evidence and explicit selection; learned retrieval,
automatic consolidation and prospective learning benefit remain unqualified.

**Design v0.1 · 17 September 2026; implementation status updated 13 December
2026.** The general product architecture remains proposed.

### A shared measurement reference

The [planar reader](../examples/qualification/planar_reference/README.md)
takes original signed residuals and a pinned assignment. A reference
offset is shared within one block. Each reading has its own bounded
local error. One path computes rational support weights. A second path
checks those weights against all readings, including coverage, without
running the search. The [diagram and derivation](experiments/results/planar-reference-2026-12-14/README.md)
show why checking measurements or pairs alone can miss a conflict.
The physical calibration and task decision remain external.

The [camera comparison](../experiments/camera_calibration01/README.md) adds an
isolated research path for geometric fitting, withheld pose checks, conditional
uncertainty and source-bound review. It preserves failed detections and keeps
metric qualification unresolved. The [physical-camera contract](engineering/PHYSICAL_INTERFACES.md#proposed-camera-and-pose-contract)
remains the future integration boundary; no live camera or physical-pose backend
is added to the qualification SDK.

The [predictive-evidence extension](EDPI_PREDICTIVE.md) implements finite
joint-scenario regret analysis within the existing engine. It proposes no action
execution and leaves coverage, physical admission and fresh confirmation to
their existing authorities. The separate landing-clock source experiment is
retained with regressions and no controller promotion. Replaceable predictive
providers are an architectural boundary; a learned predictive controller is not
implemented by this addition.

The [finite EDPI study](../experiments/edpi_finite/README.md) adds a research
selector, a small CPU physical model and a separate rational reference audit.
It integrates retained evidence through existing qualification checks and
`.nisayon.zip` review. It adds no production API, execution backend or dependency.
The selector receives permitted experiments and observations; frozen measurement
and acceptance semantics remain outside its authority. The
[responsibility diagram](EDPI_RESEARCH.md#the-architecture-follows-the-authority-boundary)
distinguishes this narrow implementation from the proposed learning architecture.
Its decision rule ties strong conventional alternatives. A
[post-hoc symmetry proof](../experiments/edpi_finite/SYMMETRY.md) identifies the
model assumption that forces the tie; adding a general planner would not resolve
that limitation.

The current-source qualification path now admits declared calibration snapshots,
retains independent checks while inputs are unknown, validates unfinished receipt
prefixes and imports pinned portable evidence for a new execution. Read the
[applicability contract](EVIDENCE_APPLICABILITY.md) and
[9 November qualification record](experiments/results/main-refresh-2026-11-09/README.md).
Read-only [summaries](CHECK_SUMMARY.md), [measurement reassessment](CHECK_MEASUREMENTS.md)
and [dependency explanations](CHECK_EXPLANATION.md) now reconstruct pinned
check packets. The JSON reader refuses nonzero values that underflow to zero;
ordinary finite floating-point rounding remains part of the declared representation.
The [browser instrument](../apps/instrument/README.md) reviews retained evidence;
it is not a live robot controller or a general execution backend. The source
[research assessment](FRONTIER_REVIEW_2026-11-09.md) keeps the owner-cost comparison
and untouched incident ahead of broader compiler or selector work.

The [bounded upstream investigation](ENGAGEMENT_INVESTIGATIONS.md) adds one
manually invoked worker over retained thread evidence. It proposes a response
or experiment and preserves a review boundary before either can occur. It is
separate from the physical experiment executor and scientific acceptance.

The workspace tools, one CPU Lift adapter, a finite diagnostic procedure,
bounded model-request interface, fresh-confirmation service and integrated
evaluator run today. The
[first case](experiments/LIFT_PROTOCOL_V3.md) retains a regression, correction and
32 paired fresh development conditions. The
[ten-case scripted comparison](experiments/MATCHED_COMPARISON.md) confirms six
incidents in each arm without a demonstrated cost advantage. The
[bounded model comparison](experiments/BOUNDED_AGENT_COMPARISON.md) also tied
on three paired repetitions of one known incident. A general intervention
compiler, adaptive experiment selector and reserved screen remain targets.
The diagrams below distinguish that proposed architecture from the implemented
finite decision mechanism. The
[README's experiment path](../README.md#how-a-correction-earns-acceptance)
describes the implemented workflow.

The temporal software harness executes scripted queues and lifecycle changes
with a virtual clock and a reference assessment. Its
[interface](experiments/TEMPORAL_INTERFACE.md) preserves missing evidence and
interrupted attempts. Robot dynamics and learned inference are outside this
software experiment's scope.

The local [native execution window](NATIVE_EXECUTION.md) now records selected
actions, actual MuJoCo physics inputs/successors, returned observations and
[native success measurements](NATIVE_MEASUREMENTS.md) through a real LIBERO
step path. Separate replay checks 200 retained physics transitions across two
diagnostic controllers, preserves their exact ordinary execution, rejects an
incompatible old successor and retains incomplete prefixes. Any-time and
terminal completion are explicit. Both full-scene diagnostic controllers still
fail their task. This implements bounded execution evidence; learned-policy
repair, independent sensing, controller reexecution and deployment acceptance
remain outside that result. The existing B2 and N100 evidence retains its
original scope.

The [bounded episode extension](experiments/results/native-episodes-2026-10-27/README.md)
adds the historical LeRobot three-call path and a predeclared first-success
ending. The maximum plan stays frozen; all calls and the terminal observation
must join to executed physics. Camera arrays retain exact typed bytes, and the
native horizon and complete-model integrity checks are preserved. This extends
execution evidence; it does not itself select or confirm a learned correction.

The A1 line has retained evidence for rights-qualified offline data,
100 normalized CPU optimizer updates and checkpoint state recovery. Its separate
robosuite 1.5.1 runtime now passes the declared qualification checks. The exact
checkpoint completes 1/10 development tasks against the required 8/10, so it is
rejected as the competent reference in this runtime. Historical trajectory
fidelity remains limited. The [runtime record](experiments/results/a1-runtime-001/README.md)
retains every producer failure, the corrections and the single-lane assessment;
neither task repair nor comparative value follows from this qualification.

The subsequent [B2 experiment](experiments/results/b2-semantic-transfer-001/README.md)
retains a real cross-version observation-convention failure. Its policy-specific
adapter restores 9/10 fresh paired tasks versus 0/10 with unchanged inputs, with
all actual network inputs checked and every downstream trajectory recomputed.
This qualifies that exact corrected reference. The one remaining task failure,
historical replay discrepancy and absence of comparative cost evidence remain.

The [portable transfer reader](experiments/TRANSFER_EVIDENCE.md) separately
recomputes B2's recorded obligations with NumPy. It provides a reproducible
evidence readback for this exact sealed case; generic correction dispatch and
the five-field agent repair interface are unchanged.

The [11 October system review](FRONTIER_REVIEW_2026-10-10.md#n020-verdict--11-october-2026)
narrows the next product test to deployment-change qualification alongside an
owner's conventional tools. The general architecture below remains proposed.
The [12 October reassessment](FRONTIER_REVIEW_2026-10-10.md#n022-system-and-frontier-assessment--12-october-2026)
retains that direction after source/evidence reconciliation and comparison with
current policy models, integration systems and learned evaluators. It identifies
change-specific decision quality and complete cost as the comparison to earn.
The existing processor packet can now also be inspected outside a workspace;
complete readback requires a verified summary, manifest and seal. This does not
provide a generic record importer or qualify deployment behavior.

The [native episode-boundary check](experiments/results/async-eval-qualification-001/README.md)
adds a specific obligation for retained evidence: a terminal observation belongs
to the episode that produced it, even when a vector environment immediately
returns the next episode's reset observation. Live control and recorded
successor observations can therefore need different values. The source-bound
correction passes 41 CPU software checks with the existing upstream metric fix;
this adds regression coverage, with comparative economics still unmeasured.

That N023 result is historical. The later
[LeRobot submission](experiments/results/terminal-observation-followthrough-001/README.md)
passes 48 native CPU checks, including the eight controls that fail on its base.
The [EXPO-FT dispatch](experiments/results/terminal-dispatch-001/README.md) and
[Retriever replay](experiments/results/replay-identity-001/README.md) corrections
extend source-specific qualification to terminal actions and recorded clocks.
They are upstream patches with retained controls, not general Nisayon adapters.
The [N-SCORE qualification](experiments/results/sequential-confirmation-001/README.md)
corrects a released binary sequential test before any runtime integration.
Its finite null counterexample does not qualify a robot sampling process.

The [accounting correction](experiments/results/cost-retention-001/README.md)
preserves measured prefixes when parent measurements are unavailable and keeps
invalid totals explicit. Complete engineering costs remain unmeasured. The
[current research decision](FRONTIER_DECISION_2026-10-14.md) calls for an owner's
real deployment choice using existing native tools, followed by fresh task
confirmation and a complete-cost comparison. N015 is awaiting existing deployed
records and a live owner choice. The Orin request and two later invitations
remain pending at the retained 16 October readback. N038's reassessment is
complete; its native identity qualification does not establish an economic advantage.

[N039](experiments/results/identifiability-001/README.md) adds a bounded offline
identifying mechanism: retain every declared hypothesis that fits the trace,
then choose a minimum-cost nonadaptive set from supplied probe predictions, or
report the pairs that remain indistinguishable. Three constructed families and
20 unit controls pass; a competent conventional probe choice ties its cost.
This module executes no probes and does not discover the hypothesis set. A
general planner and a measured reuse advantage remain unestablished.

[N042](experiments/results/decision-probes-001/README.md) extends that finite
calculation to declared correction choices. It can leave causes unresolved when
they imply the same supplied correction and confirmation requirements. All 25
new and 20 existing controls pass. This remains an offline Python API and
example, with no execution or acceptance integration. The
[N041 research and proxy readback](experiments/results/n041-decision-value-2026-10-15/README.md)
supports qualifying each observation by the decision it changes; it does not
qualify a proxy as a replacement for fresh task confirmation.

[N044](experiments/results/native-routing-001/README.md) qualifies a native
binary client-identity correction in vla.cpp; it adds no transport backend to
Nisayon. [N045](experiments/results/prediction-audit-001/README.md) qualifies a
published prediction-audit formula and its acquisition costs in constructed
probability models. It leaves the implemented finite confirmation obligation
unchanged. An owner's pre-execution signal, sampling process and complete costs
would need their own qualification before this research option could be used.

The [numerical research adapter](../experiments/ricci_numerics04/README.md) compares
solvers under shared diagnostics, then subjects a selected method to unchanged
native task and regression rules. PIQP passes the captured numerical screen but
fails controller promotion. This remains a research interface; the original
controller and product execution path are unchanged.

## Native qualification and review · 24 October 2026

The implemented `nisayon.qualification` package adds explicit project/environment
contexts, immutable cases and plans, native call witnesses, retained attempts,
read-only assessments, applicability checks and portable review bundles.
The [interface](NATIVE_QUALIFICATION.md) keeps software qualification separate
from deployment acceptance. The experimental decision-planner bridge is measured
in the [native comparison](experiments/results/native-sdk-2026-10-23/README.md);
it did not establish an advantage over the fixed probe. The
[cost assessor](COST_TARGET.md) preserves missing costs and false acceptances.
A general execution compiler and learned selector remain proposed.

New plans also freeze a bounded CPython owner-file read policy. Observed
undeclared reads or incomplete witnesses prevent acceptance; a declared data
change invalidates reuse. The [read-witness experiment](experiments/results/owner-read-witness-2026-10-24/README.md)
retains the omitted-data counterexample and the metadata-import defect found
during implementation. This is a checked boundary under explicit premises,
not complete dependency discovery. The [native flow](NATIVE_QUALIFICATION.md#python-interface)
shows execution, read-only assessment, portable review and scoped reuse.

The separate [full-weight continuation investigation](experiments/results/native-continuation-2026-10-24/README.md)
qualifies the combined LongWAM/LeRobot/Accelerate candidate on two synthetic
seeds and two A100 GPUs. Exact next-update witnesses agree on both ranks after
fresh-process resume. This is an instrumented native training experiment, not
a generic training backend in the SDK; training quality and owner value remain
unmeasured.

## Phase II: check the assigned experiment · 26 November 2026

The [physical and serving probes](../experiments/edpi_phase2/README.md) add
research adapters and retained observations without changing production contracts.
The native serving matrix separates generated placeholders from required real
camera inputs. Its revised reader checks the complete declared input assignment
as well as outputs, after seven misleading records escaped the original reader.
All 324 original decisions survive; the old reader and failures remain available.

This is a protocol-specific verification obligation. Content identity, assigned
input coverage, output semantics, evidence applicability and sufficiency are
different checks. The production SDK still withholds deployment when fresh
confirmation or required runtime/population/scoring dependencies are absent.
A software contract cannot supply an owner's missing physical acceptance rule.

## Measurements, predictions and effective execution · 3 December 2026

The [current-state map](STATE_OF_NISAYON.md) connects the implementation to its
retained experiments. Offline instrumentation now supplies typed, bounded
measurement inputs to the existing declared-check path. Finite predictive
analysis is a separate calculation over caller-supplied joint scenarios. Its
future model adapters must preserve clock, calibration, configuration and
controller identities; the calculation itself establishes none of those premises.

```mermaid
flowchart TB
    accTitle: Measurement and predictive evidence have different qualification premises
    accDescr: Captured bytes, clock bounds and calibration support declared measurement checks. Joint supplied scenarios support finite loss and regret bounds. Future model integration and predictive control remain proposed. Native simulation separately records effective commands and consequences, then applies the original task and regression obligations.
    C["Captured observations<br/>original bytes + clock identity"] --> M["Measurement checks<br/>bounds · calibration · missingness"]
    M --> Q["Declared qualification checks<br/>dependencies + fresh confirmation"]
    S["Joint loss scenarios<br/>explicit admissibility"] --> B["Finite predictive bounds<br/>regret + absolute loss"]
    B -. "proposed provider integration" .-> Q
    X["Frozen native controller experiment"] --> A["Issued and applied commands<br/>recomputed successor state"]
    A --> T["Task + numerical + regression obligations"]
    T --> R["Retained result<br/>candidate may be rejected"]
    R --> L["Read-only laboratory inspection"]
```

The phase experiment is the concrete execution test: 68 runs, 34 exact original
trajectory reproductions and 18,267 separately audited candidate clock updates.
Completion rises from 14/34 to 19/34, but three prior completions regress. The
candidate is rejected. A predicted feasible recovery must still survive the
numerical solver, controller, delivery timing and actual task constraints.

The native LongWAM record also extends the earlier synthetic continuation result:
[N100](https://gist.github.com/manfromnowhere143/d76ce08ce521b36bcf4c15383d71a6f3/67283ffad2d72ccb42b73096b3daac4401646dcb)
retains real-data native updates and 60 simulator executions across 20 distinct
conditions. It establishes bounded integration, with no observed improvement over
the released baseline. It is a separate source-specific experiment, not a learned
predictor integrated into the new finite module or a general SDK training backend.

## Implemented code and data flow

Ricci's [27 November investigation](../experiments/ricci_brain02/README.md)
adds a separate native research path: unchanged Brain 01 execution, sealed
episodes, independent numerical checks and a [read-only inspection projection](../experiments/ricci_brain02/OBSERVABILITY.md).
The projection exposes actual quantities and missing clocks without supplying
policy inputs, motor authority or qualification decisions. NL-01 owns the
laboratory view; RB-02 owns these physical semantics. The later
[Numerics04 comparison](../experiments/ricci_numerics04/RESULTS.md) passes its
captured-QP screen but rejects both native controller substitutions. Physical
control and fresh-confirmation gates remain open. No production kernel or
evidence format is replaced.

These components exist in current source. The workspace CLI starts
commands and retains engineering records; MCP provides context and navigation.
Both are separate from the experiment and assessment interfaces. Entry points bind
their own case, assets and execution budget. There is no general dispatch layer
connecting the offline probe planner to a robot.

```mermaid
flowchart TB
    accTitle: Implemented task experiments and their readers
    accDescr: Lift pairs and successive slider changes have separate execution stores and acceptance rules. Lift evaluates fresh pairs and costs. The slider reconstructs assigned actions, recorded outcomes and accepted lineage from its own receipts.
    W["CLI and MCP<br/>Workspace context"]:::contract -.-> B["Explicit experiment<br/>entry points"]:::contract
    B --> I["Lift deployment<br/>configuration.py<br/>conditions.py"]:::execution
    I --> X["Fresh paired assignments<br/>confirmation_service.py"]:::execution
    X --> L["Closed-loop execution<br/>execution_store.py · lift.py"]:::execution
    L --> R["Manifest, history<br/>and measurements"]:::record
    R --> E["Task checks and costs<br/>evaluation/confirmation.py<br/>evaluation/costs.py"]:::contract
    B --> C["Slider campaign<br/>succession.py"]:::execution
    C --> P["Reserve reset panels<br/>Bind both references<br/>and the proposal"]:::contract
    P --> T["MuJoCo feedback<br/>slider_native.py"]:::execution
    T --> H["Attempts, trajectories<br/>and decision receipts"]:::record
    H --> V["Recompute decisions<br/>and accepted history<br/>succession_review.py"]:::contract
    classDef contract fill:#e8f1f8,stroke:#496985,color:#13283b,stroke-width:1.5px
    classDef execution fill:#14364b,stroke:#168aad,color:#ffffff,stroke-width:1.5px
    classDef record fill:#eef5f4,stroke:#2c7a7b,color:#123b3c,stroke-width:1.5px
    classDef gate fill:#fff3dd,stroke:#9c6a19,color:#533600,stroke-width:1.5px
```

The research studies below have separate readers. They supply evidence
about specific mechanisms and measurements. They cannot promote a controller
in either task experiment.

```mermaid
flowchart TB
    accTitle: Research observations and their limits
    accDescr: Physical and serving studies verify assigned inputs and outputs. Camera studies retain image fits and pose hypotheses while metric qualification remains unresolved. Ricci records support scientific inspection without motor authority.
    N["Native research probes<br/>physical dependencies<br/>and serving inputs"]:::execution --> P["Frozen source, raw arrays<br/>and failed attempts"]:::record
    P --> A["Check assigned inputs<br/>and scoped outputs"]:::contract
    A --> U["Mechanism finding<br/>Deployment remains open"]:::gate
    CA["Camera calibration<br/>shared corners and fixed<br/>development folds"]:::execution --> CE["Images, fitted models<br/>and pose hypotheses"]:::record
    CE --> CV["Check numerical fits<br/>and reference conditions"]:::contract
    CV --> CU["Metric qualification<br/>remains unresolved"]:::gate
    RB["Ricci simulations<br/>Brain 01, phase<br/>and numerics"]:::execution --> RE["Episodes, causal checks<br/>and regression tests"]:::record
    RE --> RV["Inspect commands, clocks<br/>and model observations"]:::contract
    RV --> LV["Read-only laboratory view<br/>No motor authority"]:::gate
    classDef contract fill:#e8f1f8,stroke:#496985,color:#13283b,stroke-width:1.5px
    classDef execution fill:#14364b,stroke:#168aad,color:#ffffff,stroke-width:1.5px
    classDef record fill:#eef5f4,stroke:#2c7a7b,color:#123b3c,stroke-width:1.5px
    classDef gate fill:#fff3dd,stroke:#9c6a19,color:#533600,stroke-width:1.5px
```

| Inspect | Implementation | Verification and limit |
|---|---|---|
| Workspace entry points | [CLI](../src/nisayon/cli.py), [MCP](../src/nisayon/mcp_server.py), [workspace](../src/nisayon/workspace.py) | [Workspace tests](../tests/test_workspace.py); developer permissions do not isolate evaluation answers. |
| Native software qualification | [SDK and CLI](NATIVE_QUALIFICATION.md), [runner](../src/nisayon/qualification/runner.py), [read witness](../src/nisayon/qualification/reads.py) | [Controls](../tests/qualification/) and [installed commands](REVIEWER.md#read-the-decision). Exact source, data and environment identities, observed calls and bounded owner reads. Software acceptance leaves deployment unresolved. |
| Evidence review and reuse | [Portable reader](../src/nisayon/qualification/bundle.py), [applicability](../src/nisayon/qualification/reuse.py) | [Portable review contract](PORTABLE_REVIEW.md); no owner code executes during review. Procedure, observations and verdict have separate reuse requirements. |
| Complete owner cost | [Cost target](COST_TARGET.md), [active-effort recorder](../examples/qualification/owner_effort/README.md), [prospective comparison](OWNER_COMPARISON.md) | Setup, retries, review and declared charges are included; missing costs stay unknown. The twofold target remains unproven. |
| Closed-loop execution and retention | [Execution store](../src/nisayon/engine/execution_store.py), [Lift adapter](../src/nisayon/engine/lift.py), [history](../src/nisayon/engine/history.py) | [Execution tests](../tests/engine/); the measured physical model is the pinned simulator, not a hardware guarantee. |
| Contact and control changes | [Writer](../src/nisayon/engine/contact_transition.py), [signal reader](../src/nisayon/engine/contact_rules.py), [reference policy](../src/nisayon/engine/contact_reference.py) | [Results](experiments/results/contact-transition-2026-12-14/README.md) and [adverse controls](../tests/engine/test_contact_transition.py). Simulated installations and one named continuation. |
| Successive changes | [Writer](../src/nisayon/engine/succession.py), [MuJoCo adapter](../src/nisayon/engine/slider_native.py), [reader](../src/nisayon/engine/succession_review.py) | [Recovery and concurrency](../tests/engine/test_succession.py), [review controls](../tests/engine/test_succession_review.py). One deterministic task, one fixed rule, local cooperating writers. |
| Fresh task confirmation | [Producer service](../src/nisayon/engine/confirmation_service.py), [assessment](../src/nisayon/evaluation/confirmation.py) | [Frozen obligation](evaluation/CONFIRMATION_OBLIGATION.md); source identity and task progress must both hold. |
| Cost accounting | [Reconciliation](../src/nisayon/evaluation/costs.py), [regressions](../tests/evaluation/test_evaluation_costs.py) | Nested measurements count once; invalid or unmeasured cost remains explicit. |
| Bounded integration cases | [Temporal runtime](../src/nisayon/engine/temporal_runtime.py), [processor cases](../src/nisayon/engine/processor_case.py) | [Temporal interface](experiments/TEMPORAL_INTERFACE.md); constructed software execution and retained readback, with no robot-performance inference. |
| Phase II research proxies | [Source and observations](../experiments/edpi_phase2/README.md), [assigned-input reader](../experiments/edpi_phase2/audit/verify_v2.py) | Native physical/serving distinctions and retained reader failures; no owner enrollment, task confirmation or acquisition advantage. |
| Camera calibration research | [Fitting backends](../experiments/camera_calibration01/backends.py), [numerical review](../experiments/camera_calibration01/verify.py) | [27-fit study](../experiments/camera_calibration01/README.md); 34 software controls, failed detection retained, independent physical references still required. |
| Ricci scientific inspection | [Research execution](../experiments/ricci_brain02/README.md), [contract and examples](../experiments/ricci_brain02/OBSERVABILITY.md) | Source-bound offline reconstruction; phase and QP findings remain development evidence. No live telemetry, exact controller checkpoint or deployment acceptance. |
| Physical measurement checks | [Offline module](../src/nisayon/instrumentation/), [contract](engineering/PHYSICAL_INTERFACES.md) | Captured bytes and justified bounds; hardware calibration and physical truth remain external. |
| Predictive sufficiency | [Finite module](../src/nisayon/engine/predictive.py), [mathematics](EDPI_PREDICTIVE.md) | Exact supplied-scenario bounds; unknown coverage and physical authorization remain explicit. |
| Declared decision probes | [Finite API](../src/nisayon/engine/identifiability.py), [controls](../tests/engine/test_decision_probes.py) | Exact bounded enumeration; supplied models and labels are premises. |
| Confirmation research | [Prediction-audit qualification](../scripts/experiments/qualify_prediction_audit.py), [cost challenge](../scripts/experiments/challenge_prediction_audit_cost.py) | Exposed finite arithmetic, separate from the production confirmation service. |
| Upstream investigation | [Bounded worker](../src/nisayon/engagement_agent.py), [controls](../tests/test_engagement_agent.py) | [Manual invocation and review](ENGAGEMENT_INVESTIGATIONS.md); no automatic delivery, experiment execution or lesson promotion. |

### Declared checks and portable continuation

Reused observations retain their exact verified producer bytes. Decoding a value
does not authorize changing the bytes bound by its receipt. The
[23 November regression](experiments/results/evidence-reuse-2026-11-23/README.md)
covers ordinary JSON encodings through review, export/import and continued
execution, with calibration invalidation and unknown-input controls.

This implemented path uses trusted handlers and an explicitly reviewed dependency
model. It does not infer complete dependencies. Inputs, earlier observations,
scoring and required confirmation have separate roles.

The [combined-change example](../examples/qualification/compound_change/README.md)
uses these interfaces unchanged. One prior evidence state supplies eligible
records; separately accepted parent verdicts are not fused into acceptance of
their combination. Configuration and history bind the combined observation,
scoring and confirmation. Its separate reader reconstructs the complete finite
assignment and both measurement phases. The baseline reaches the same decisions
and check plans. The companion [finite proof](experiments/results/compound-decision-proof-2026-12-13/README.md)
calls the existing identification engine while keeping mandatory measurement
and confirmation obligations outside the model-label decision.

The [accepted-episode audit](../examples/qualification/sequential_audit/README.md)
places a stopping rule inside one observation handler. Its input pins the
maximum draw schedule, method, reference assumptions and code. Its output is
the ordered label prefix. A second handler reconstructs the first permissible
stop. A separate mandatory confirmation precedes review. The portable reader
checks SDK receipts and recomputes the arithmetic using its own recurrence.
The stopping logic lives entirely in the example.

```mermaid
flowchart TB
    accTitle: Declared check execution and portable continuation
    accDescr: The executor captures current declared inputs and checks prior receipts against a reviewed dependency model. Missing inputs withhold dependent checks; invalid acquisition stops execution. Eligible work is reused or executed, mandatory confirmation runs, and record inspection checks every completed receipt. Portable import verifies a supplied digest and reconstructs records without executing handlers; a new execution is still required.
    M["Reviewed model and trusted handlers"] --> B["Capture declared current inputs"]
    C["Combined configuration + known history<br/>A and B verdicts do not imply AB"] --> B
    B --> Z["Failed acquisition<br/>retain failure; execute no checks"]
    P["Previous evidence state"] --> A["Recompute applicability"]
    B --> A
    A --> K["Run or reuse eligible checks"]
    Audit["Optional audit input<br/>frame · order · reference · stopping rule"] --> B
    A --> U["Unknown input<br/>withhold affected checks"]
    K --> F["Execute required fresh confirmation"]
    K --> E["Retain attempts and receipts"]
    F --> E
    U --> E
    Z --> E
    E --> R["Inspect complete or unfinished records"]
    R --> X["Export permitted evidence<br/>local portable packet"]
    X --> J["Capture once · verify expected digest<br/>reconstruct with recorded checker"]
    J --> S["Summary · measured relation · dependency explanation<br/>read-only; no handler execution"]
    S --> V["Bounded JSON display<br/>unsigned; original packet required for verification"]
    X --> I["Verify expected digest and records<br/>import into a new private root"]
    I -. "new execution with current inputs" .-> B
    R --> D["Scoped result or unresolved<br/>deployment authority remains separate"]
```

| Mechanism | Source and controls |
| --- | --- |
| Explicit applicability and receipts | [Planner](../src/nisayon/qualification/applicability.py), [controls](../tests/qualification/test_applicability.py) |
| Combined-change example | [Execution and separate review](../examples/qualification/compound_change/README.md), [controls](../tests/qualification/test_compound_change.py); existing SDK, no multi-parent acceptance primitive |
| Finite joint-evidence proof | [Proof and retained results](experiments/results/compound-decision-proof-2026-12-13/README.md), [controls](../tests/qualification/test_compound_decision_proof.py); supplied finite states, no coverage guarantee |
| Snapshot acquisition and partial checks | [Executor](../src/nisayon/qualification/checks.py), [acquisition](../tests/qualification/test_check_acquisition.py), [unknown-input controls](../tests/qualification/test_partial_inputs.py) |
| Exact-byte reuse | [Executor](../src/nisayon/qualification/checks.py), [independent regression](../tests/qualification/test_reused_native_bytes.py); reuse preserves verified bytes, not a newly serialized equivalent |
| Unfinished record reconstruction | [Prefix controls](../tests/qualification/test_check_prefix_review.py); incomplete execution cannot hide a corrupted completed receipt |
| Pinned portable continuation | [Transport and import](../src/nisayon/qualification/check_bundle.py), [import controls](../tests/qualification/test_check_import.py), [calibration continuation](../tests/qualification/test_import_calibration.py) |
| Packet summary | [Reader contract](CHECK_SUMMARY.md), [source](../src/nisayon/qualification/check_summary.py); outcome remains unadjudicated |
| Measurement reassessment | [Contract](CHECK_MEASUREMENTS.md), [source](../src/nisayon/qualification/check_measurements.py); only explicitly selected captured relations |
| Recorded dependency explanation | [Contract](CHECK_EXPLANATION.md), [source](../src/nisayon/qualification/check_explanation.py); declared graph, no physical causality |
| Evidence instrument | [Application](../apps/instrument/README.md), [export contracts](../src/nisayon/ui_export/contract.py), [tests](../tests/ui_export/) |

The browser source displays recorded scenes, older native comparison packets,
and check-summary JSON with optional measurement and dependency-explanation
companions. The consumer checks bounded schemas and source association; it does
not execute the dependency planner or measurement checker. A saved projection
is not authenticated by its own source fields. Native bound-read v2 and check
archives still require Python/CLI review; see
[the browser format boundary](PORTABLE_REVIEW.md#connect-the-instrument).

The expected digest establishes byte identity, not truth or permission. A new
execution supplies current inputs and trusted code; importing a bundle does not
transfer a decision. Native/subprocess I/O, mutable state, environment, timing,
reset semantics and exogenous inputs still need an adequate declared contract.

The proposed architecture below describes what further components would need to
do. Its compiler and general selector are not additional implemented services.

## The problem we intend to own

A learned policy works in one deployment and fails after a change. Its engineer
has a recording, a code diff, several plausible explanations, and an expensive
way to test each one. Nisayon should turn that situation into a sequence of
valid experiments and a correction that survives fresh confirmation.

The first boundary is policy integration: observation freshness and transforms,
action interpretation, chunk queues, inference timing, controller settings, and
reset state. The first backend is one pinned CPU MuJoCo/robosuite stack with a
frozen policy. The measured backend is qualified only for this finite interface;
other policy families and physical hardware remain unqualified.

The output is a tested correction, its executable regression case, its cost,
and its remaining uncertainty. An unresolved result is useful when it names
the observation needed to distinguish incompatible explanations.

## The proposed system

```mermaid
flowchart TB
    accTitle: Proposed Nisayon architecture
    accDescr: The general architecture is proposed. Existing bounded adapters, confirmation and case records provide its foundation. A proposed general compiler checks intervention dependencies before a worker executes them. Every result includes uncertainty and cost; an owner comparison and separate repeat-use case must justify expansion.
    I[Versioned case<br/>Working and changed deployments] --> A[Engineer or agent<br/>Hypotheses and candidate corrections]
    Q[Qualified backend capabilities<br/>State, reset, clocks and replay] --> C
    A --> C[Proposed general compiler<br/>Intervention and dependency checks]
    C --> W[Backend worker<br/>Execute valid plan in closed loop]
    C --> U[Unresolved<br/>Required observation or capability]
    W -->|observed outcome and cost| A
    A -->|frozen correction| F[Confirmation evaluator<br/>Fresh reserved conditions]
    F --> R[Scoped result<br/>Accepted, rejected or unresolved]
    W --> H[Case history<br/>Attempts, evidence and regressions]
    R --> H
    U --> H
    H -. "value still unproved" .-> V[Owner comparison<br/>Matched quality and complete cost]
    V -. "then qualify reuse" .-> N[Separate untouched incident]
```

## Component boundaries

Start with one Python codebase and separate execution processes. Each component
earns distribution when measured throughput, fault isolation, or customer
deployment requires it.

| Component | Responsibility | Output and boundary |
|---|---|---|
| Case capture | Bind deployments, task, failure and relevant assets | Versioned references; large recordings remain in existing storage |
| Backend adapter | Reset, snapshot, execute and report actual actions | Explicit capabilities; unsupported operations remain unsupported |
| Experiment compiler | Resolve intervention effects and dependencies | Executable plan or a named validity rejection |
| Selector | Choose the next useful experiment within budget | Start with competent conventional selection; evaluate adaptive planning separately |
| Finite probe calculation, implemented offline | Separate supplied hypotheses or declared correction choices | Exact nonadaptive subsets within 12 hypotheses/16 probes; caller supplies predictions, error bound, costs and decision labels; no execution |
| Worker | Execute a plan and measure its outcome | Trace, process state, measurement state and cost stay separate |
| Confirmation evaluator | Assess a frozen correction on fresh conditions | Scoped result under a frozen obligation |
| Case history | Preserve outcomes, explanations, patches and regressions | Reuse requires a new applicability check |

An existing coding agent reads code, proposes hypotheses, and writes candidate
patches. The agent is replaceable. Typed experiment semantics, execution, and
confirmation belong in ordinary software. The current workspace MCP server
supports engineering these components; it is not their product API.

## Contracts before optimization

The first product records should be small typed Python objects with explicit
serialization versions. Introduce the following when the first adapter needs
them; do not generate empty schemas for an imagined platform.

| Object | Required information |
|---|---|
| `Case` | Working and changed revisions; policy and assets; task predicates; failure reproduction; allowed changes |
| `BackendCapabilities` | Reset semantics; supported snapshots; hidden state; clocks; random streams; observed replay behavior |
| `Intervention` | Changed mechanism; activation time; duration; reset needs; diagnostic substitution or deployable edit |
| `ExecutionPlan` | Input identities; operations to recompute; retained state; declared assumptions; budget |
| `Run` | Intended and executed actions; observations; process result; measurement validity; costs; artifacts |
| `ConfirmationProtocol` | Frozen patch; reserved conditions; outcome, progress and constraint obligations; stopping rule |
| `RepairReport` | Accepted, rejected or unresolved within the protocol; retained evidence; applicability limits |

A `Run` can finish successfully as a process and still contain an invalid
experiment. A valid experiment can leave the decision unresolved. Avoid a
single `success` boolean across these layers.

Runtime transformations also have to preserve relationships among components.
The [parallel-evaluation source audit](experiments/results/eval-copy-graph-001/README.md)
shows why. Copying processors separately can isolate each worker yet disconnect
the postprocessor from the state its preprocessor updates. The retained control
then produces target `101` where the sequential reference produces `11`.
The [native follow-through](experiments/results/eval-copy-native-001/README.md)
reproduces the same defect through installed pipelines and the complete evaluator
with scripted CPU policy/Gym fixtures. The connected copy passes all thirteen
controls; this does not qualify arbitrary learned policies or devices.

For a worker-context change, check three separate obligations: required
references remain connected within the worker; mutable state is separated
between workers; and the declared input/action trace agrees with the sequential
reference under matched state and randomness. Source-specific ownership rules
must distinguish deliberate sharing from forbidden sharing. A single connected
copy satisfies the inspected processor controls, not every possible policy or
runtime. Nisayon does not yet infer these contracts or verify them generically.
This is a concrete requirement for a future qualification adapter, grounded in
an existing upstream decision.

## Evidence ladder

Each transition requires its own executed evidence. A later success cannot repair
an unsupported earlier binding, and an earlier software check cannot stand in for
a task outcome.

```mermaid
flowchart TD
    accTitle: Evidence required for a deployment decision
    accDescr: Inputs and rights lead to an executable numeric operation, then runtime behavior, task competence, a fixed intervention, fresh confirmation, a matched value comparison and separate repeat use. A failure or unknown at any layer stops stronger claims while preserving earlier supported results. Comparative value and repeat use remain unproved.
    A["Inputs, rights and provenance"] --> B["Bound numeric operation"]
    B --> C["Qualified runtime semantics"]
    C --> D["Development task competence"]
    D --> E["Fixed intervention<br/>weights held constant"]
    E --> F["Fresh confirmed task outcome"]
    F --> G["Matched conventional comparison<br/>decision quality and complete cost"]
    G --> H["Separate untouched incident<br/>repeat use before expansion"]
    X["Invalid · failed · unresolved"] -. "stop stronger claim; retain evidence" .-> A
    X -.-> B
    X -.-> C
    X -.-> D
    X -.-> E
    X -.-> F
    X -.-> G
    X -.-> H
```

## Intervention validity

An intervention changes a mechanism. That change determines what must be
recomputed. For the first adapter, **a full closed-loop rerun is the reference
implementation**. Partial reuse must agree with it under stated premises.

| Change | Consequence to check |
|---|---|
| Action or controller output | Recompute affected future plant state and observations |
| Observation transform | Recompute policy inputs and all affected descendants |
| Chunk length, queue alignment or timing | Reconstruct the action schedule; old indices and timings may be inapplicable |
| Controller state or reset | Account for integrators, queues and recurrent policy state |
| Physics, geometry or solver version | Requalify state interpretation and numerical continuation |
| Random draw order | Verify coupling of disturbances; an equal seed alone is insufficient |
| Revised policy from episode start | Recompute its reachable prefix before using a later snapshot |
| Diagnostic oracle observation | Label the substitution; remove it from a deployable correction |

```mermaid
sequenceDiagram
    accTitle: Proposed intervention and confirmation sequence
    accDescr: The compiler checks a proposed intervention, the worker executes supported plans, and the evaluator assesses a frozen correction on fresh conditions. Unsupported requests and every observed result are retained. This is the proposed architecture.
    participant Agent
    participant Compiler
    participant Worker
    participant Evaluator
    participant History
    Agent->>Compiler: Case and proposed intervention
    Compiler->>Compiler: Check capabilities and affected dependencies
    alt Unsupported inference
        Compiler-->>Agent: Named rejection or missing observation
    else Executable experiment
        Compiler->>Worker: Plan with explicit inputs and budget
        Worker-->>Agent: Outcome, trace, validity and cost
        Worker->>History: Retain attempt
        Agent->>Evaluator: Freeze one selected correction
        Evaluator->>Evaluator: Run fresh reserved conditions
        Evaluator->>History: Record scoped result
        Evaluator-->>Agent: Accepted, rejected or unresolved
    end
```

**Established principle.** In a deterministic acyclic dependency graph with
complete read dependencies, recomputing all descendants of a changed node and
retaining unaffected inputs gives the same result as full recomputation.
Induction in topological order proves it. That is ordinary dependency reasoning.
The difficult engineering lies in whether the graph includes the real state,
timing, numerical behavior, and dynamic dependencies. A checksum cannot answer
that question. Differential tests can reveal omissions; passing tests do not
prove a complete model of reality.

## What the decision means

Bind the owner's outcome predicate, time window and stopping/continuation
behavior before choosing a correction. Bind the target population, sampling
unit and physical initial-state pairing before interpreting an interval. The
[recorded endpoint comparison](experiments/results/decision-endpoint-001/README.md)
reproduces opposite PushCube pipeline rankings for first-hit and deadline
success on the same trajectories. More precision cannot settle an unspecified
objective. Rescoring a fixed trajectory is valid for an alternative measurement;
changing when the robot stops changes the execution and requires a new run.
These are intake requirements, not an implemented general ranking backend.

Let `H` be retained evidence and `M(H)` the explicitly declared models consistent
with it. Let `A(m)` be the corrections satisfying the task under model `m`.
The robust decision asks for one common correction:

```text
there exists r such that, for every m in M(H), r belongs to A(m).
```

A different correction for each surviving explanation is insufficient to choose
what to deploy. When no common correction can be justified, the next experiment
should separate explanations that recommend incompatible actions.

This formulation connects to active diagnosis, robust decision theory, and
experimental design. We have not established a new theorem, an efficient general
solver, or a universal causal identification procedure. The near-term research
question is whether this discipline changes the cost and quality of a real
engineering decision. [Source map](SOURCES.md)

### Implemented finite decision mechanism

The [bounded API](../src/nisayon/engine/identifiability.py) implements a narrower
case of that question. `assess_decision` retains all hypotheses consistent with
the supplied observation and error bound, then reports whether their labels
agree. A label covers both the correction and its confirmation requirements;
the caller must justify and freeze that equivalence before outcomes. The code
checks complete, nonblank labels but cannot validate their physical meaning.

`minimum_decision_probe_plan` separates differently labelled pairs. For each
such pair, at least one selected prediction coordinate must differ by strictly
more than twice the common absolute error bound. Touching error balls remain
ambiguous. Exact nonadaptive subset enumeration minimizes positive integer
observation costs, then probe count and lexical identifiers. The bound is
12 supplied hypotheses and 16 probes; these costs are not measured owner effort.

```mermaid
flowchart TB
    accTitle: Implemented offline decision assessment and probe planning
    accDescr: Caller-supplied predictions, error bounds and labels determine a finite set of consistent hypotheses. No survivors means model mismatch. Agreement on one label can coexist with several possible causes. Different labels motivate a finite separating-probe calculation, which returns a plan or unresolved pairs. No branch executes probes or grants task confirmation.
    I["Declared models and observation<br/>error bound · correction/confirmation labels"] --> H["Retain every consistent hypothesis"]
    H -->|none| M["Model mismatch<br/>no decision label"]
    H -->|one label| A["Declared decision agrees<br/>cause may remain uncertain"]
    H -->|different labels| D["Decision unresolved"]
    D --> P["Supplied probe pool and costs<br/>minimum separating subset"]
    P -->|separable| S["Proposed probes and witnesses<br/>execution remains separate"]
    P -->|not separable| U["Unresolved within the pool<br/>retain indistinguishable pairs"]
    A -. "candidate only" .-> F["Fresh task confirmation still required<br/>not assessed by this module"]
    S -. "after separately valid execution" .-> F
```

When all supplied hypotheses share one label, the plan can require zero probes.
No matching hypothesis instead yields model mismatch and no label. The API
always reports `task_confirmation: not_assessed`, and the original full-cause
assessment remains separate. The constructed example costs one for the declared
decision and four for full identification; competent conventional grouping also
costs one. It establishes neither validated decision equivalence nor a saving.

A correction may restore a software invariant while changing a convention learned
by existing weights. Bind the checkpoint's training-time processors, masks and
policy context to their deployment counterparts before accepting such a remedy.
For example, the open [GR00T padding-mask proposal](https://github.com/NVIDIA/Isaac-GR00T/pull/741)
keeps strict masking opt-in for released-checkpoint compatibility. Its structural
controls do not determine the task effect of changing that setting on fixed
weights. A serving-only change, fine-tuning under new semantics and training from
scratch are distinct interventions with different costs and confirmation needs.

Likewise, a proxy can preserve overall policy ordering without resolving the
specific deployment choice. The [rank readback](experiments/results/proxy-ranking-readback-001/result.json)
illustrates that distinction. Qualify the proxy against the decision it will
support; model-ranking evidence alone does not validate a repair-ranking rule.
These are experiment-design requirements, not implemented GR00T execution or
sim-to-real transfer guarantees.

## Trust and evaluation

The trusted scope includes parsers, adapter semantics, task predicates, state
capture, measurement, and the confirmation evaluator. Counting only a small
checker would understate it. Solver output can carry an independently checked
artifact where the problem permits one; empirical outcomes still depend on
measurement and operating conditions.

During a comparison, freeze task criteria and reserve confirmation cases outside
the solver's accessible environment. Use separate processes, storage credentials
or machines as required. The full-access developer launchers are convenient
engineering tools; they do not isolate a benchmark. Keep held-out answers out
of shared notes and agent context. Freeze retrieval at the evaluation cutoff.

The first acceptance result covers a finite declared set. Broader stochastic
claims require a justified sampling model and statistical protocol. No automotive
or aerospace safety conclusion follows from a manipulation experiment.

## Storage and growth

The implemented workspace uses Git-tracked JSON notes and checkpoints, plus
ignored local command logs and session snapshots. Unique record files avoid a
shared append-buffer race. Git worktrees keep concurrent changes separate. This
works for a small engineering team and is deliberately easy to inspect.

For product execution, introduce a transactional run registry and an object
store when jobs and assets require them. SQLite is a reasonable first local
registry. Keep large videos and checkpoints out of Git. Store hashes as content
identifiers and preserve provenance; never interpret a hash as scientific
validation. At larger scale, a queue can dispatch the same typed plans to workers
without moving acceptance logic into the agent.

Adapters should depend on a small backend protocol. Begin with one working
adapter. Add a second backend only after the first result survives the baseline.
Keep simulator-specific state and timing semantics at the adapter boundary.

## Implementation order

1. Engineering tools, shared memory and recovery. **Implemented foundation.**
2. One pinned backend and a measured reset/replay qualification. **Historical Lift
   backend complete; A1 runtime qualified under its declared checks, checkpoint
   competence rejected at 1/10. B2's exact semantic adapter qualifies its separate
   legacy-policy reference at 9/10 fresh paired conditions.**
3. One integration regression, full rerun, and invalid-replay control.
   **Implemented in bounded cases.**
4. Explicit intervention checks and fresh correction confirmation.
   **Implemented for declared adapters and finite obligations; general compilation
   and population guarantees remain unproved.**
5. The historical three-arm experiment. **Two development comparisons reached
   parity; the reserved screen remains unrun and unallocated.**
6. Finite offline cause and decision probes. **Implemented in N039/N042;
   competent conventional calculations tie. No execution bridge or owner value
   established.**
7. An independently owned deployment decision, fresh confirmation and complete
   comparative costs. **Current value milestone; Orin and two later invitations
   remain unqualified.**
8. A separate untouched repeat-use case, then adaptive selection, reusable
   qualification or another backend only where measured evidence supports them.

[Next experiment](RESEARCH_PLAN.md) · [Development](DEVELOPMENT.md) · [README](../README.md)
