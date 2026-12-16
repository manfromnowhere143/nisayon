# Ricci Brain · 16 December 2026

[N128](../experiments/ricci_schedule/README.md) retains all 40
starts on exposed resets. 36 finished, 22 with continuous
coverage, and four stopped unresolved. [Check all histories](../experiments/ricci_schedule/REPRODUCE.md).
Read the scoring correction before interpreting the pairs. Keep the
staged wait, OSQP A and N117 unchanged. The separate receiver did
not meet its entry condition. Next test two release targets with
the same source timer. The 15 ms targets used a different wait and
returned after 20 ms. Require actual delivery inside the budget before
comparing scheduling again. Preserve all stops and the N127 controls.

### Previous receiver comparison

[N127](../experiments/ricci_receiver/README.md) tested driver, worker
and shared-source delay. [All 45 measured attempts](../experiments/ricci_receiver/MEASUREMENTS.md)
reconstructed from reset through 29,084 releases. Thirty-one finished,
17 also met every receiver deadline and 14 stopped unresolved. Three
stops overlapped system sleep. Preserve all starts. Direct access to
the encoder covered all three imposed 22 ms driver delays. It lost
joint comparisons on ordinary and worker-delay trials outside those
windows. The development gate closed. Keep OSQP A and its fallback.
No N117 change or fresh confirmation.

On trial 9 both 2 ms and 1 ms physics steps gave seven completions in
eight controlled loss assignments. Different assignments stopped.
Both completed at 0.5 and 0.25 ms. [Reproduce all four checks](../experiments/ricci_receiver/REPRODUCE.md).

[N128](../experiments/ricci_schedule/README.md) follows up the
gap at trial 7. The [earlier outage comparison](experiments/results/actuator-receipt-2026-12-14/OUTAGE.md)
and all disclosed resets remain development evidence.

# Ricci Brain · 15 December 2026

[N126](../experiments/ricci_service/README.md) completed the read-only
service API. Native reconstruction covered 91 earlier histories and
eight new attempts. Two sham/hold pairs and two timing-instrumentation
pairs finished the same exposed reset. Three earlier N122 completions
had a required backup computed late. No historical outcome changed.

The [72 controlled services](../experiments/ricci_service/SCREEN.md)
and [20 follow-ups](../experiments/ricci_service/FOLLOWUP.md) found one
interruption on retained OSQP at a 1 ms physics step. Three ankle-row
vetoes ended the run before any landing correction could act. A finished
at 2, 0.5 and 0.25 ms. Keep A and its fallback. Stop warning development
here. No fresh enrollment or change to N117. [Check the records](../experiments/ricci_service/REPRODUCE.md).

[N125](../experiments/ricci_warning/README.md) reproduced both N124
falls after a single lost reply. The third exposed D reset also fell
with every reply on time. The original live block 7 remains unresolved.
A 2 mm change at transfer kept the left support estimate reliable in
the first two cases. A warning and immediate response reached identical
commands and finished those same two D services in measured time.
[All three A attempts](../experiments/ricci_warning/MEASUREMENTS.md)
ended on timing losses. The [declared test](../experiments/ricci_warning/DEV.md)
stopped before fresh enrollment. Keep the OSQP fallback and N117 unchanged.

[N125 replay](../experiments/ricci_warning/REPRODUCE.md) retains the
interrupted services. The block 7 timing preference changed under
integration refinement in N126.

[N124](../experiments/ricci_recovery/README.md) kept the objective,
row limits and receiver deadline. A, B and C finished the same six
of eight paired services. D finished five with two falls. Selective
PIQP reached the simulated drive on 12 of 12 retries. The seven
unresolved runs ended in [timing losses](../experiments/ricci_recovery/MEASUREMENTS.md#seven-unresolved-stops).
No policy advanced. Keep the controller and N117 unchanged.

The [two exposed pairs](../experiments/ricci_recovery/FOLLOWUP.md)
and [eight N124 seeds](../experiments/ricci_recovery/evidence/confirmation/index.json)
are now development material.

[N123](../experiments/ricci_deadline/README.md) separated assigned
waits from CPU work. Neither sliced schedule improved completion on
six fresh resets. All three stops ended with timely vetoes at the
[lower right ankle roll bound](../experiments/ricci_deadline/FOLLOWUP.md).
Six offline witnesses pass every row tolerance. None was actuated.

N124 tests that question against fallback and the
[earlier solver comparison](../experiments/ricci_numerics04/RESULTS.md).
The [six N123 resets](../experiments/ricci_deadline/evidence/confirmation/index.json)
remain development evidence.

[N122](../experiments/ricci_state/README.md) kept the default unchanged.
A through E achieved 7, 9, 8, 9 and 9 full services in ten paired blocks.
None qualified for further testing under the frozen rule. All eight
unresolved stops ended in three timing losses. Start with the [terminal
sequences](../experiments/ricci_state/MEASUREMENTS.md#eight-terminal-sequences).
Separate dispatch, elapsed solver time, thread CPU and validation before
testing another correction. Preserve the original task, guard and
inspection. Exclude the ten [panel seeds](../experiments/ricci_state/evidence/panel/index.json)
as well as all prior resets from fresh confirmation. N117, the unsent
request and closed reserve remain separate.

[N121](../experiments/ricci_boundary/README.md) tested worker return
near 40 ms and the [information needed for six viable schedules](../experiments/ricci_boundary/INFORMATION.md).
Protected pending dispatch recovered two matched B41 runs. No
general scheduler gain. Do not infer full-task performance from a
surviving calendar. The [memory experiment](../experiments/ricci_boundary/CARRY.md)
isolated a stop on one seed. N122 tested the vector intervention
with measured feedback and fresh conditions.

Start with the [measured receiver study](../experiments/ricci_timing/README.md).
The 39 timed histories and 12 diagnostic trajectories replayed.
The fresh timing criterion failed. Immediate, pending and protected
dispatch each completed both clear attempts and neither held attempt.
Protection used both reservations, then the job at 229 occupied more
than two periods. Compare controlled load and service times near 40 ms
with false forecasts and the original guard. Keep command validation,
worker availability and device application separate. No hardware
qualification or change to the N117 gate.

Use the [research API](../experiments/ricci_research/README.md) for
G1 simulation, sensor histories, local branching and restart. Reproduce
the [timing contrast](../experiments/ricci_research/RECOVERY.md) before
changing any controller. With [one busy worker](../experiments/ricci_research/OCCUPANCY.md)
three of six successful pairs lost completion. Check actual receiver
validation, sender availability and the operation after setdown.
The timing rule is modeled. The [contact grids](../experiments/ricci_research/CONTACTS.md)
are separate reduced simulators. Preserve the original producers, failed
controller changes, N117 physical gate, unsent request and closed reserve.

# N118 · Check the recording plan before acquisition · 15 December 2026

[The hold reader](reviews/hold-2026-12-15/README.md) ships in source
0.3.0rc10. Resume [N117](prompts/n117-external-decision.md) only with
a permitted matched placement. Before viewing outcomes, record the
owner's current action and change criterion. Establish which instants
count. For a continuous scalar requirement, pin the plan and independently
justify the rate, error, timing and loss bounds. Check plan resolution
with `python -m nisayon.instrumentation --kind hold`. Audit actual
acquisition times separately. Preserve recovery and the next operation.
The illustrative numbers do not apply to a robot. Keep the reserve
closed and the request unsent.

# N117 · Waiting for a matched placement · 15 December 2026

[Physical intake stopped](reviews/paired-states-2026-12-15/README.md)
at the missing post-compensation tracker record. Resume the [N117 brief](prompts/n117-external-decision.md)
only with a new permitted record. Keep unseen values closed until
the owner states the action they would take today, the result that
would change it, the tolerance and which instants count. Keep the
unsent [request](reviews/decision-2026-12-15/EXTERNAL.md#smallest-request-to-the-record-owner)
and ask for time coverage, independent bounds, actual applied revision,
reset, recovery and the next placement. For a continuous hold, check
[what an extra reading could resolve](reviews/paired-states-2026-12-15/HOLD.md).
Do not assign the illustrative rate to a robot or repeat dataset intake.

Source 0.3.0rc9 now checks paired initial states and every recorded
state link in Lift intake. Rescan old native inventories. The original
trace still matters and full adjudication is unchanged. Retain the
negative results, original 32-pair rule, closed reserve, owner comparison
and untouched reuse case. No new contact, acquisition, hardware, spending
or release authorization. The dated launch brief below records the start.

# N117 launch · 15 December 2026

**Start with [the N117 engineering brief](prompts/n117-external-decision.md).**
Can one new, independently measured observation change a real decision
about a robot after a correction? The nearest missing input is a
[matched corrected UR5 placement](reviews/decision-2026-12-15/EXTERNAL.md#smallest-request-to-the-record-owner)
with the applied revision, independent error bound, tolerance, recovery
and next operation. The request is unsent. No owner is enrolled.

1. Read the repository instructions, [voice](VOICE.md) and [memory index](../memory/INDEX.md).
   Check Git identity, both heads and uncommitted changes. Run `nisayon start`
   and `nisayon start --focus 'paired reset identity external placement clock complete cost'`.
   Reconcile changes since [the illustrated review](https://github.com/manfromnowhere143/nisayon/commit/6cda52be686754e438fb9e4e86d02e7c91c82717).
   Source is 0.3.0rc8. Hosted v0.2.0 has older functionality.
2. Apply the [25-area standard](engineering/FRONTIER_2026-12-03.md) and
   the [case-specific methods](prompts/n117-external-decision.md#choose-the-method-for-the-case).
   Check primary research, simple alternatives and actual measurement
   validity. Registration alone leaves qualification incomplete.
3. Inspect at most one new permitted record. Use the [four-hour owner intake](OWNER_COMPARISON.md#intake-and-selection)
   and [cost screen](COST_TARGET.md). If no record changes eligibility,
   retain the precise missing field and stop. Keep the full comparison
   and separate untouched incident open.

[The evidence map](reviews/progress-2026-12-15/README.md) links the
measurements and reproducible plots. [N115](reviews/verification-2026-12-15/README.md)
withdrew the cost and agreement claim in all seven classes. In [N116](reviews/paired-2026-12-15/README.md)
no tested method cleared every quality gate. [The power review](reviews/paired-limits-2026-12-15/README.md)
rules out 80% acceptance at 300 pairs on the specified 12% and 18%
independent models with the same information. The 750-pair example is
exploratory. Check reset independence and whether the joint outcomes
are possible under the actual task before another design.

**Keep the reserve closed, the failed 31/32 and the fresh confirmation
requirement.** No new hardware, spending, contact or release authority.
The dated entries below preserve earlier decisions and their scopes.

# N116 · Paired inference and reset identity · 15 December 2026

The [N116 development comparison](reviews/paired-2026-12-15/README.md)
reconstructs [N115](reviews/verification-2026-12-15/README.md) and bounds
the 300-pair fixed score's worst false acceptance at 4.55427% under IID
pairs. Twelve of fifteen forward changes had high retained disagreement.
Nine had unequal margins that forced it. No tested method cleared all
interior quality gates. A late alarm missed 30,684 early approvals on
100,000 deliberately mislabelled paths. Check independent reset identity
before the first irreversible decision.

Keep the reserve closed, the original confirmation requirement and all
prior negative findings. The [replication brief](prompts/n116-paired-inference.md)
gives the exact gates. Qualification and owner costs remain open. The
[corrected placement request](reviews/decision-2026-12-15/EXTERNAL.md#smallest-request-to-the-record-owner)
is unsent. No package version change or hosted software release.

# Fixed-weight verification stopped on development · 15 December 2026

[0.3.0rc8 verification](reviews/verification-2026-12-15/README.md)
withdrew the joint agreement and cost claim in all seven classes.
On 120 shared reset blocks ordinary deterministic early stopping gave
the exhaustive answers with 9,843 candidate checks. Guarded finite reuse
took 12,156. The rate rule resolved 24 of 102 assignments and tied its
simpler sequential control. A5 missed an early lift regression. The
declaration mutations produced eight false approvals in both routing
proxies. Keep the old confirmation requirement and negative sender result.

Do not spend the reserve. G3 failed and G4 and G5 cannot be adjudicated.
See the [review brief](reviews/verification-2026-12-15/REVIEW.md) for the
unfilled roles and the [failure ledger](reviews/verification-2026-12-15/anomalies.json)
before another study. No review or request was sent. Resume when there is
a [permitted corrected placement](reviews/decision-2026-12-15/EXTERNAL.md#smallest-request-to-the-record-owner),
a competent matched owner workflow and a separate untouched incident.
Require the independent physical bound and the following operation.
Use `bash experiments/fixed_weight/replicate.sh` for archived data only.

# Measurement coverage and the missing UR5 placement · 15 December 2026

The [0.3.0rc7 intake comparison](reviews/coverage-2026-12-15/README.md)
checks each recorded Lift step. The old screen offered review on all 11
damaged copies. An explicit traversal and the new screen caught all 11.
A matching summary can still conceal a lost final row. Use the original
execution store and full evaluator for the decision. The historical bundle
alone returns unresolved. No new confirmation was run.

The companion workbook reports model metrics. Do not repeat this intake.
Resume with the [unsent request](reviews/decision-2026-12-15/EXTERNAL.md#smallest-request-to-the-record-owner)
for one permitted matched corrected placement, its active revision, frame,
task limit, independent measurement bounds, reset or recovery and next
operation. Use the [owner comparison](OWNER_COMPARISON.md) before seeing
new outcomes. Reserve a different incident for reuse. No physical or
economic result, enrollment, contact or hardware authority follows.

# Whole-change review and the external measurement gate · 15 December 2026

Use the [0.3.0rc6 source candidate](reviews/decision-2026-12-15/README.md).
A trusted digest for `receipt.json` and the linked records allow
`nisayon review receipt.json --change --sha256 SHA256` to check the
whole change. The two corrected paths tied on 14 exposed controls.
Keep the exact historical reader transition and writer checks.

Start the next decision with the [UR5 intake and unsent request](reviews/decision-2026-12-15/EXTERNAL.md).
The 20 rows are all uncorrected. Resume on a permitted post-change
measurement matched to a known target, with the applied revision, frame,
reference error bound, task limit, reset or recovery and next operation.
Reuse the [owner protocol](OWNER_COMPARISON.md) and four-hour ceiling.
The reviewer pilots and camera comparison are prepared only. No owner,
transfer, complete-cost, physical or deployment result is established.
Keep Lift A and B consumed, G1 conditional, hosted CI manual and v0.2.0
separate.

# Installed packet review · 14 December 2026

Start with the [0.3.0rc5 source candidate](reviews/sdk-discovery-2026-12-14/README.md)
and [confirmation example](QUICKSTART.md#run-a-change-that-fails-confirmation).
Use `nisayon discover` and `nisayon review FILE --identify` outside a
checkout. Preserve the slider reader and its byte-pinned dependencies.
The earlier Lift assignments are consumed. Keep the hosted prerelease
separate. An independent owner incident and measured actuator reference
remain external requirements.

# Two panels of simulated lifts · 14 December 2026

Review [the frozen sender experiment](experiments/results/lift-sender-2026-12-14/README.md)
with the installed 0.3.0rc4 source candidate. The 31/32 rule failed
one required lift. The periodic and fixed event baselines beat it
under a common cap. Two disjoint pairs explain the minimum number of
violations after exposure. All A and B assignments are consumed.
Preserve the frozen artifacts. No further tuning can turn B into
another confirmation. The external recorder and owner gates remain open.

# A sender choice from one observation · 14 December 2026

Use the [exact reading and error examples](experiments/results/lift-threshold-2026-12-14/ORDER.md).
The single-packet reader checks 71 direct trajectories. The wider
uncertainty limit depends on allowing intermediate settings. The
initial setup failure and package identity change are retained.
Keep all 32 resets exposed. Test any future selector on new assigned
conditions before claiming transfer.

# One setting across several lifts · 14 December 2026

Run `uv run --frozen python -m examples.qualification.lift_threshold.check`.
The [study](experiments/results/lift-threshold-2026-12-14/README.md)
starts with a setting that failed on the next 32 resets. Follow the
whole-range exclusion through to the three-reset conflict. A setting
exists for each pair but none works for all three. The [recipient
check](../examples/qualification/lift_threshold/README.md) uses four
linked archives and no producer. These resets are exposed. Keep the
failed result and avoid reusing them for fresh confirmation. The
separate actuator intake still awaits an authorized external record.

# A shared planar reference · 14 December 2026

Run `uv run --frozen python -m examples.qualification.planar_reference.study`.
The [proof reader](../examples/qualification/planar_reference/README.md)
checks whether one bounded translation can fit a whole block. Read the
[primary comparison and subsequent sensitivity check](experiments/results/planar-reference-2026-12-14/README.md)
together. Pairwise checking tied at the two planned limits. At other
limits three observations can be necessary. Use the existing evidence
before proposing another comparison. A physical claim still requires
authorized captures, independent positions and justified bounds.
Keep the separate actuator intake paused until eligible evidence arrives.

# What can a drive observation establish? · 14 December 2026

Run `uv run --frozen python -m examples.qualification.g1_observation.compare`.
The [source candidate](../examples/qualification/g1_observation/README.md)
also exports one observation for review without the simulator.
[Verified trajectories and timing controls](experiments/results/g1-observation-2026-12-14/README.md)
leave a specific next question. Can a target capture distinguish the
two application histories under a measured clock bound, with a reference
that survives the reporting failure? Qualify that relationship before
using real task labels. The owner comparison and the supervised pad
study remain open. No reserved conditions were used.

# G1 drive during one held command · 14 December 2026

Run `uv run --frozen python -m examples.qualification.g1_latch.review`.
The [60 runs](experiments/results/g1-latch-2026-12-14/README.md)
include two opposed pairs in the 220 g history. Both repeated from
the installed copy. Only trials 15 and 16 still disagreed with a finer
step inside interval 333. Both intact controls completed. At 332 and
334 all eight interventions completed.

Keep this numerical qualification attached to the claim. Next measure
whether the intended runtime can independently distinguish a retained
command from missing drive during the hold. Establish clock alignment,
sample loss and shared failure modes before interpreting a partial log.
The physical pad pilot is separate. No held-out confirmation was opened.

# G1 fallback inputs during a blocked proposal · 14 December 2026

Run `uv run --frozen python -m examples.qualification.actuator_receipt.review --outage`.
The [source and installed runs](experiments/results/actuator-receipt-2026-12-14/OUTAGE.md)
reproduced the 180 g guard stop. Preparing a fallback in the serial
receiver missed 530 and 531. Inline and separate preparation met all
three deadlines with a live sensor driver. The extra process supplied
no additional timely fallback. Reusing the first input changed all 29
torques twice. The comparison does not establish physical actuation.

At 529 the two new calls took 2.499 and 3.053 ms. The old 54.054 ms
call used no secondary solve and has no corresponding thread CPU clock.
Its cause remains unknown. Keep the controller unchanged. Next obtain
target evidence of capture, admission, fallback availability and the
device latch through an independently observed sender outage. Preserve
the exposed histories and the separate supervised pad pilot.

# G1 receiver timing and the next release · 14 December 2026

Run `uv run --frozen python -m examples.qualification.actuator_receipt.review`
and `uv run --frozen python -m examples.qualification.actuator_receipt.comparison`.
The [receiver study](experiments/results/actuator-receipt-2026-12-14/README.md)
covers 28 simulations and two separate installed repeats. All eight
ordinary tasks finished. Three validations exceeded 20 ms. One policy
took 16.783 ms and reached a checked result at 24.835 ms.

A later 62.93 ms wait removed an apparent recovery on the 180 g history.
Even instantaneous return after validation lost the next two releases.
With imposed 40 ms occupation the robot used release 531 and finished.
One nanosecond later the run stopped. The [comparison](experiments/results/actuator-receipt-2026-12-14/CLOCKS.md)
also found that two prior exchanges sufficed for every ambiguous local
receipt under a 100 ppm sensitivity assumption.

Next instrument dispatch, validation, latch, backup availability and
sender release on the intended runtime. Determine where the policy spent
54.05 ms on the exposed loss at 529 before proposing an intervention.
Use a common workload to compare skip, pending and bounded observation
processing. Keep the device clock relation unresolved without calibration.
No new admission, fresh confirmation or hardware operation. The supervised
pad measurement pilot remains separate.

# G1 inertial prediction and review · 14 December 2026

Run `uv run --frozen python -m examples.qualification.command_delivery.review --inertial`.
The [audit](experiments/results/command-delivery-2026-12-14/AUDIT.md) separates
the original 158 trials, 16 installed repeats and 48 new simulations.
Prediction with the preceding inertial sample preserved completion at 175.
Moving the delay one release either way removed the task difference.
The `--installed` report shows one timing reversal. Keep confirmation closed.
The next delivery comparison needs measured end-to-end service on the
intended runtime. Preserve the previous contact result and the pad pilot
as distinct decisions.

# G1 command timing and controller memory · 14 December 2026

Start with `uv run --frozen python -m examples.qualification.command_delivery.review --full`.
The [comparison](experiments/results/command-delivery-2026-12-14/README.md) checks 158 simulated
trials. The [instructions](../examples/qualification/command_delivery/README.md) include
a two-trial native smoke case. Both selective numerical methods completed
the fixed panel. No method qualified when service times counted. Leave
fresh confirmation closed. The previous contact result remains unresolved.

One issued action can depend on an observation from a release whose
own command never reached the plant. At 175, updating the filter alone
reproduced the completed trajectory. At 378 that shortcut missed a
touchdown reference change. A separate check recovered the distinction
but exceeded the available interval twice at 175. The [installed repeat](experiments/results/command-delivery-2026-12-14/INSTALL.md)
also exceeded that interval on the filter alone, with unchanged simulated
consequences under imposed timing. The inputs are now
exposed. Do not use them as terminal evidence.

Next measure the full path on the intended runtime, including dispatch,
sensor age, supervisor availability and output transport. Compare skipping,
one pending input and bounded observation processing under identical
workload traces. Preserve overrun costs, missed completions and every
lost release. Hardware operation and the supervised pad pilot are separate.

# Contact change, service and the station reference · 14 December 2026

Start with `uv run --frozen python -m examples.qualification.contact_transition.review`.
Read the [decision and results](experiments/results/contact-transition-2026-12-14/README.md)
and [native instructions](../examples/qualification/contact_transition/README.md).
At 0.35 the two isolated changes completed both development resets and
the combination fell twice. The live 0.50 change advanced in development.
The next proposal fell. Confirmation of the retained pair stopped at tick
333 on one of two reserved conditions. Do not treat its acceptance as a
restored physical state. All recorded conditions are now exposed.

One additional solve restored two simulated continuations under a fixed
clock but both calls exceeded 20 ms. The bounded alternative exhausted
its iteration limit. A replacement must meet residual and delivery checks
together before new confirmation. A separate station study found a
failed frozen policy even as the best available measurement radius rose.
Both dispatch rules passed the next panel. The [pad intake](../examples/qualification/pad_pilot/README.md)
is blank and awaits an independently qualified instrument. No hardware
or owner-value decision has been earned.

# Rechecking an evolving campaign · 14 December 2026

Start with `uv run --frozen python examples/qualification/succession/review_prefix.py`.
The [comparison](experiments/results/verified-prefix-2026-12-14/README.md)
repeats the exposed fixed sequence. The [session](../examples/qualification/succession/README.md#reuse-a-verified-history)
reduced median elapsed time from 4.922 to 2.310 s on one machine. It
retains the whole verified prefix in memory. It never skips a rollout.
The two valid histories require separate checkpoints despite identical
accepted parents. Continue historical stores with their original writer.

The next comparison needs observed restart patterns, an independently owned
change and complete workflow costs. No physical, learning or owner advantage
follows from the local timing result.

# Successive qualification on a guided slider · 13 December 2026

[Run or inspect a campaign](../examples/qualification/succession/README.md).
Two changes advanced, two failed protected requirements and one lacked a
terminal observation. The [recorded comparison](experiments/results/succession-2026-12-13/README.md)
includes the original speed limit, a lost worker, the complete retry,
fresh final confirmation and the timing disadvantage against conventional
verification. Keep the finite task, trusted measurements and population
questions separate. The earlier inspection example retains its own scope.

# Inspection stopping rules and command outcomes · 13 December 2026

The [inspection example](../examples/qualification/sequential_audit/README.md)
compares five methods on 16 cases. Start with the
[retained decisions and counterexample](experiments/results/sequential-audit-2026-12-13/README.md).
Both sequential implementations request 247 labels. Early statistical
acceptance can disagree with a full review, even under valid random order.
Keep the example and require a separate owner comparison for a cost claim.

For automation, [read the decision](REVIEWER.md#read-the-decision).
The [installed checks](reviews/sdk-cli-publication-2026-12-13/README.md)
preserve six malformed-input controls and distinguish invocation failure
from rejection. Use source from the same revision for execution and review.

# Combined evidence after two changes · 13 December 2026

The [combined-change example](../examples/qualification/compound_change/README.md)
uses the existing SDK and retains 72 assigned records. All three workflows reach
19 adoptions, one rejection and four unresolved decisions per 24 configurations;
SDK and dependency check plans match. Each arm makes 46 analytic observation
calls. Keep the example; no new selector or complete-cost advantage is justified.

The separate [finite proof](experiments/results/compound-decision-proof-2026-12-13/README.md)
uses existing identification on eight exposed cases, including shared error,
empty joint evidence, absent confirmation and model identification with a
straddling mandatory interval. Its 156 constraint orders pass. The
[integration review](reviews/compound-integration-2026-12-13/README.md) records
fresh software checks. These are authored software/mathematical findings;
physical adequacy, independent owner value and a second untouched case remain open.

Read the [assessment](engineering/COMPOUND_EVIDENCE.md) and retained negative
comparisons before proposing a selector. The next substantive extension needs
an owner-admitted decision with discriminating observations, independently
qualified measurement, actual installation/history evidence and complete work
accounting. Existing measured research and unrelated interface work retain their
own evidence and gates. No hardware operation or website deployment occurred.

# Reviewer verification · 12 December 2026

Start with the [reviewer guide](REVIEWER.md). The source now has a single small
proof with adoption, rejection, missing-evidence refusal and portable review.
The SDK walkthrough separates released-wheel commands from current-source
extensions. Research explanations, results and diagrams remain in place.

The [checkpoint](../memory/checkpoints/reviewer-path-2026-12-12.md) and
[verification record](reviews/reviewer-path-2026-12-12.json) retain the local
implementation checks and their limits. Public-source integration was authorized
on 12 December after that local-only record; hosted Actions remain manual-only.
The camera-change direction and existing owner/physical gates remain unchanged.
Earlier entries remain verbatim below.

---

# Retriever third merge verified · 7 December 2026

Linfeng merged #29 at 02:04:38 UTC as `b6764a595982a6fde9e7e57a4970a93be6270fcf`.
The [acceptance update](contributions/review-2026-12-07.md) and
[receipt](contributions/retriever-29-merge-2026-12-07.json) verify all seven files
against tested head `95f6fde`. This is his third merge of Daniel-authored
Retriever PRs: #3, #23 and #29. His own #25/#26 are excluded. Merged-commit CI
passed, including its docs build; the separate docs workflow was cancelled.
The 642 local passes/two skips remain yesterday's results, not new execution.

The [dated memory successor](contributions/learning/2026-12-07/README.md) records
accepted integration while preserving the original eight cases, five candidate
procedures and adverse findings. Use its explicit catalogue path for later tasks;
the no-argument selector still uses the frozen 6 December snapshot. The updated
64-row ledger has six merged/twelve open/four closed authored external entries;
other threads retain their earlier read times. The monitor purpose now records
completed review and no reply due. No upstream message was sent.

Next: read only substantive new review, regression or source changes. Current
Retriever main has later ingestion and flow/storage work; six contribution files
remain identical and one guide changed terminology. Do not apply the old whole-
release tests to that later source. Camera-change admission, independent physical
references, owner value and prospective memory benefit remain separate gates.
The earlier pending-acceptance descriptions below are historical.

---

# Contribution memory retained · 6 December 2026

The [contribution memory interface](CONTRIBUTION_MEMORY.md) retains a frozen
64-row portfolio, eight contrasting cases and five candidate procedures. It
verifies source bytes and recorded-time/family exclusions, then prepares JSON
for the existing bounded investigator. Technical correctness, author adoption,
upstream merge and owner benefit remain separate; the MuJoCo reference mistake,
superseded LeRobot work and Retriever review correction are retained.

The [verification](contributions/learning/2026-12-06/verification.json) records
118 passing related tests, no skips, and local warm-read cost. The assessment
compares nine primary sources through 3 December, including November OpenAI and
Anthropic practice and December 3 LongMemOS. No model calls, autonomous messaging
or procedure promotion were introduced. All five procedures remain candidates;
prospective learning benefit and independent owner value remain unmeasured.

Next: read the matching source packets before reuse; freeze one procedure before
later cases arrive and compare the existing workflow at equal full cost with an
unrelated interference case. Keep live review obligations and the admitted
camera/physical mission ahead of optional memory optimization. Correct this
catalogue through a new dated record and superseding note, preserving old evidence.

# Retriever synchronization submitted; recording follow-through complete · 6 December 2026

[Retriever #29](https://github.com/openretriever/retriever/pull/29) corrects the
zero lower bound in multiprocessing synchronized scheduling. The
[native packet](experiments/results/retriever-sync-2026-12-06/README.md) retains
original failures, exact source, worker-level regressions and changed-condition
confirmation: 14/14 assigned records versus 9/14 on original source. The local
suite passes 642 tests with two skips. Hosted release gates, Rerun 0.38 and docs
checks pass on `95f6fde`; maintainer acceptance remains pending. Review also exposed NaN starvation;
both schedulers now filter non-finite candidates, with 15 further regressions
and a verified technical reply.

The earlier #3/#23 recording work is merged. Linfeng completed his #25/#26 replay
follow-ups; the current release passes 41 recording checks. No further reply was
requested on #23. LeRobot's author adopted the separate sharding corrections and
received our [successful recheck](experiments/results/lerobot-sharded-2026-12-06/author-recheck.json).
The [GR00T terminal-metadata amendment](experiments/results/groot-terminal-2026-12-06/README.md)
is also delivered. These states supersede the earlier delivery notes below.

Next: handle concrete review on the submitted work and verify accepted source.
Camera-change qualification remains the research priority. Independent physical
measurements, full owner-cost comparison, untouched transfer and Ricci controller
qualification remain open. Nisayon's own hosted Actions remain manual-only;
external upstream CI is reported separately. No package release or website
deployment is implied by this source publication.

---

# Native consumer qualification and continuation · 6 December 2026

The [LeRobot sharding case](experiments/results/lerobot-sharded-2026-12-06/README.md)
retains a local amendment, staged failures and fresh constructed confirmation.
Seven regressions pass; the original converter fails four added cases. Candidate
readers preserve all assigned source identities in the bounded fixtures under
PyAV and TorchCodec. This is software qualification, not a physical or owner-value
result. No LeRobot message or PR has been delivered for this case.

The [contribution review](contributions/review-2026-12-06.md) records merged
Retriever #3 and open, tested #23. Its source/CI evidence is distinct from
maintainer acceptance. Camera-change qualification remains the core roadmap;
independent measurement, owner cost/transfer and Ricci controller gates stay open.
Hosted Actions remain manual-only. This source publication changes no package
version or website deployment.

---

# Camera-change roadmap and continuation · 5 December 2026

Read the [next mission](engineering/ROADMAP_2026-12-05.md) and its
[source ledger](engineering/roadmap-sources-2026-12-05.json). The next proposed
implementation is a recorded camera-change case through the existing qualification
SDK, following decision and dataset admission. Keep independent metric references,
complete owner-cost comparison and Ricci's controller gates explicit. No new
experiment or implementation capability is established by this documentation update.

The README, research plan, release record and affected engineering decisions now
expose this recommendation. Historical results and existing diagrams retain their
original scope. Hosted Actions remain manual-only; missing hosted runs are not passes.

---

# Documentation reconciliation · 4 December 2026

The README, capabilities, release record, research plan and three main system
diagrams now include CameraCalibration01 alongside Numerics04. Camera measurement
is the immediate research priority; the separate Ricci continuation retains its
regression gates. The experiment index no longer labels the November study as
the latest result. Historical protocols and source evidence are unchanged.

---

# Camera calibration qualification · 4 December 2026

Read the [camera assessment](engineering/CAMERA_CALIBRATION.md) and
[CameraCalibration01](../experiments/camera_calibration01/README.md). The offline
study retains 13 assigned public images, 12 detections, 27 fits and 216 checked
validation pose hypotheses. The spline configuration overfits this small corpus;
equivalent rational models agree. All metric decisions remain unresolved because
target dimensions and independent physical references are not established.

The selected direction is task-specific calibration qualification using existing
evidence interfaces. Next: define the actual camera, gripper-relative measurand,
optics/clock settings and independent reference; compare on fresh workspace
measurements before testing selective recalibration. Do not infer physical
acceptance, originality or industry leadership from the software study. The
34 camera controls and 100 instrumentation regressions pass. Ricci's controller
regression and independent owner-value gates remain open.

---

# Numerical comparison and rejected control substitutions · 4 December 2026

Read [Numerics04 results](../experiments/ricci_numerics04/RESULTS.md),
[reproduction](../experiments/ricci_numerics04/REPRODUCE.md) and the
[retained evidence packet](experiments/results/ricci-numerics04-2026-12-04/README.md).
Eight configurations produce 40,608 audited trials on 1,692 captured problems.
PIQP passes the numerical screen but both full controller substitutions fail
native non-regression across 68 new simulation episodes. The original controller
remains unchanged. All 136 old/new episode manifests and outcomes are audited.

Next proposed investigation: selective solver escalation after an original
admission refusal, requiring exact preceding command/observation prefixes and
freshly simulated downstream physics. Numerical, nominal and regression gates
remain prerequisites for fresh confirmation and predictive control. Physical
calibration and independent owner value remain open. Final selected software
checks pass 62 tests. The complete native stores remain local; the public corpus
supports numerical reproduction. No physical robot experiment is claimed.

---

# Source reconciliation · 3 December 2026

Read the [current workstream map](STATE_OF_NISAYON.md),
[publication record](experiments/results/progress-2026-12-03/README.md),
[predictive analysis](EDPI_PREDICTIVE.md) and
[rejected phase-clock candidate](../experiments/ricci_phase03/README.md).
The public source includes the completed November interface and December
instrumentation, exact finite prediction analysis and retained native evidence.
Numerical diagnosis and nominal regression remain prerequisites to a new control
candidate. Physical calibration, fresh confirmation and independent owner-value
comparison remain open. Historical records below retain their dates and scope.

---

# Ricci: inspect decisions before changing control · 27 November 2026

Read [RB-02 results](../experiments/ricci_brain02/RESULTS.md),
[reproduction commands](../experiments/ricci_brain02/README.md) and the
[scientific inspection contract](../experiments/ricci_brain02/OBSERVABILITY.md).
The unchanged Brain 01 producer has 34 new native development episodes and a
raw audit of the 202 historical episodes. The candidate remains unpromoted.
Task-phase arithmetic crosses a strict guard; nine terminal rejected QPs have
independently checked feasible witnesses under the original tolerances.
The next correction must isolate numerical phase semantics before broader
physical information-value or morphology claims.

Final selected checks comprise 96 experiment tests, 57 production evidence-I/O
tests, eleven historical trajectory reproductions and six exact physics/sensor
replays. The two read-only inspection examples bind actual quantities and model
identities. No live telemetry, complete controller checkpoint, motor authority
or deployment acceptance follows. Fresh confirmation and owner-cost value remain
open. Public summaries do not replace the raw stores required for full replay.

This update continues public ancestry and excludes private session history.
The earlier negative results and source handoffs remain below.

---

# Phase II: review assigned inputs before claiming a correction · 26 November 2026

Read the [Phase II packet](../experiments/edpi_phase2/README.md),
[reproduction commands](../experiments/edpi_phase2/REPRODUCE.md) and
[publication checks](../experiments/edpi_phase2/evidence/publication-validation.json).
The physical proxy retains its failed XML identity control and corrected native
copy. The serving matrix retains 324 native software outcomes and the proposed
narrow validator. Its supplementary reader checks all 1,170 assigned input arrays
and rejects seven mutations accepted by the old reader. Both readers and the
before failures are included. No learned policy or task is run in this serving
study. Original protocol/source/data identities are preserved by the projection.

No owner is enrolled; fresh 32-pair task confirmation, complete-cost value and
acquisition advantage remain open. The next action is an owner-defined serving
acceptance contract and permitted raw reproducer, then economic preflight and
prospective decision discriminability. Preserve the original finite symmetry
result and avoid another nondiscriminating acquisition campaign. Cumulative
adaptation and embodiment research retain their prerequisites.

This public source follows the existing public ancestry. It excludes private
session history, cloud account records, contact drafts and model weights. Website,
package tags and hosted-workflow triggers have separate authority and receipts.
The earlier dated source handoffs below retain their historical scope.

---

# EDPI qualification and structural limit · 26 November 2026

Read the [finite experiment](../experiments/edpi_finite/README.md),
[symmetry proof](../experiments/edpi_finite/SYMMETRY.md),
[research direction](EDPI_RESEARCH.md) and
[publication validation](../experiments/edpi_finite/evidence/publication-validation.json).
The raw observations, exact frozen sources, reference audit and portable SDK
review are included. The B2 reproduction matches all twenty exposed numerical
traces, retaining 0/10 unchanged and 9/10 corrected outcomes and the remaining
failed condition. This is not new fresh confirmation or hardware validation.

The four-case active campaign makes the expected decisions at full budget, but
its decision selector ties cost-aware static, coverage and uncertainty selection
and adds computation. A later permutation argument proves that this acquisition
model forces the tie. The executable audit verifies 16,331 state/budget examples
and every relevant retained choice. Keep the corpus as a correctness and
abstention control; do not promote it to evidence of comparative superiority.

The public-source relocation executes all 264 frozen trials again. All fields
other than measured timing agree with the retained trials. The 16 finite unit
tests, 16 mutation refusals, three parser refusals, six SDK controls, five portable
controls and B2 array readback pass. All 374 production source/test/lock files
match the research checkout that ran the earlier regression group. This is not
a fresh full-repository or hosted-CI claim. The first auditor's six omissions
remain reproducible, and the supplemental audit is separate. New diagrams were
rendered and inspected in both themes after correcting dark-theme label loss.

The next value gate remains an independently owned consequential change under
the [owner protocol](OWNER_COMPARISON.md). Before spending on another selector
comparison, establish that justified hypotheses and observations can distinguish
its experiment choices from competent selective checks. Charge complete costs
and preserve mandatory fresh confirmation, then require an untouched incident.
No owner was enrolled by this study. Cumulative adaptation and embodiment research
remain downstream; the sigmoid is a candidate empirical model, not a universal
physical law. Earlier source handoffs below retain their dated evidence scope.

---

# Ricci physical experiment · 24 November 2026

Ricci Brain 01 now has a reproducible CPU reference simulation, an inspectable
contact/load estimator and torque-limited whole-body controller, a separate
evidence adapter, paired comparisons and a general-purpose architecture direction.
Begin with the [Ricci README](../experiments/ricci_brain01/README.md) and
[machine continuation](../work/experiments/ricci-brain-01-2026-11-24/continuation.json).
The [research handoff](../work/experiments/ricci-brain-01-2026-11-24/HANDOFF.txt)
states the next questions, source identities, freshness rules and acceptance gates.

The 202-episode experiment passes nominal qualification but finds no candidate
completion gain: 17/28 for both baseline and candidate. The candidate does not
advance. Investigate action choice versus effective delay in the exposed compound
rescue, and repair nominal sensitivity to contact-solver changes before broader
claims. All published results retain the reference-model and grasp-fixture limits.

This is a source update on existing public ancestry. Engine and UI code, the
website and release tags are unchanged. Private session history is excluded.
The earlier engine handoff remains below with its own evidence and open gates.

---

# Continue Nisayon · 23 November 2026

Read [AGENTS.md](../AGENTS.md), [voice](VOICE.md), the
[current source record](experiments/results/source-refresh-2026-11-23/README.md),
[architecture](ARCHITECTURE.md), [capabilities](CAPABILITIES.md),
[contribution audit](contributions/retrospective-2026-11-23.md) and
[owner protocol](OWNER_COMPARISON.md). Run `nisayon start --focus 'subject keywords'`
and inspect retained source before proposing another experiment.

Current check execution preserves exact verified producer bytes during reuse.
The independent regression went from eight failures / three passes to 11 passes.
Changed calibration invalidates; tampered artifacts reacquire; unknown inputs
remain unresolved. Portable import cannot skip required fresh confirmation.
The three-cell native selective-check comparison reaches the same decisions but
favors the native baseline in observed machine time. Complete costs are unknown.

The FSDP source-transition packet qualifies the reviewed current loader on two
CPU/Gloo ranks. It preserves mixed-state values and borrowed dictionaries while
releasing an explicitly owned source before assignment. A late-clear control
fails. Full preparation, CUDA offload, GPU memory and training remain unrun.
Use the exact-byte archive and offline verifier; do not transfer older GPU claims.
Existing Accelerate #4447 is the follow-through path, not a new PR opportunity.
Upstream communication or reopening still needs specific authorization.

Combined local public-source validation: 2,841 Python passes / 80 explicit skips
across all 180 test files, 622 frontend passes, strict types and production build.
Forty-five catalog-related UI controls passed after regeneration. All 325 tested
Python source/test/config hashes, 13 interfaces and 122 catalog module hashes
verify. All 18 diagrams render in both themes; changed diagrams were inspected.
The source record retains failed invocations and exact limits. Hosted Actions
remain manual-only and were not dispatched; local tests are not a hosted pass.

Ricci is a sibling concept surface, not a validated robot or live controller.
Its active uncommitted UI work is excluded from this release; its owner retains
reference and visual acceptance. Keep that worktree intact. Website deployment
and the tagged v0.2.0 wheel are unchanged. Public source descends from existing
public ancestry; never push private canonical main or all refs.

The historical audit reconciles 58 attributable PR records, with three explicit
reference-only records. LeRobot #5295 is merged with all four final signal tests
executed and the fix retained; that is not LongWAM model validation. Merge,
author-branch adoption and internal incorporation remain separate outcomes.

The next scientific gate is an independent owner with a consequential decision,
matched information, competent selective checks, fresh task confirmation and
complete costs, then a separately selected untouched case. Prepared protocols,
upstream adoption and correspondence do not establish owner enrollment, a
completed economic comparison, generalization or competitive superiority.
