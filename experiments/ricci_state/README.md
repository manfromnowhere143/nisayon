# Should Ricci forget a solution that arrived too late?

**Keep the existing controller.** Restoring the previous solution
completed eight of ten simulated tray services. Clearing it completed
nine, tying both feedback alone and starting every solve cold.
With only the assigned timing losses, every policy completed every
service. None met the [rule for further testing](PLAN.md#evidence-and-decision).

A [later check of timing](../ricci_service/README.md#what-the-clocks-say)
found three completed clearing trials with a required fallback computed
after the receiver edge. The original task scores stand. The additional
check concerns what could have been ready in time.

N122 · 15 December 2026 · Local G1 simulation · 20 ms receiver deadline

[Trial results and costs](MEASUREMENTS.md) · [Design](DESIGN.md) ·
[Reproduce](REPRODUCE.md) · [Live evidence](evidence/panel/index.json) ·
[Report](evidence/report.json) · [Controlled histories](evidence/diagnostics.json)

## What changed

Ricci can compute a command that arrives too late to use. That
computation may still update its estimate of foot contact and its
starting point for the next optimization. We kept the observations,
filter and supervisor. We varied only the acknowledgement and the
primal vector used to initialize the next solve.

The [receiver](trial.py) binds validation time and disposition to the
exact job and reply. The [worker](worker.py) resolves the checkpoint
before becoming available. The checkpoint is the vector immediately
before the calculation. A timely controller veto leaves the update in
place. A missing acknowledgement cannot trigger restoration. The driver
records the selected command and its subsequent simulated application
separately. [Tests](test_service.py) check the actual OSQP arguments.

Each of ten previously unused resets ran under all five arms in
balanced order. Two sole-friction settings crossed ordinary service,
isolated delays at landing and withdrawal, and two delay clusters.
Completion required setdown, withdrawal of both palms and return for
inspection. Numerical tolerances, control constraints, stopping rules
and the one-period actuation delay stayed fixed.

| Arm | After a late reply | Live completions | Assigned timing only | Assigned solver iterations |
| --- | --- | ---: | ---: | ---: |
| A · Original digest | Keep | 7/10 | 10/10 | 942,450 |
| B · Feedback | Keep | 9/10 | 10/10 | 942,450 |
| C · Restore | Restore the pre-call vector | 8/10 | 10/10 | 939,225 |
| D · Clear | Omit initialization on the next solve | 9/10 | 10/10 | 950,100 |
| E · Always cold | Omit initialization on every solve | 9/10 | 10/10 | 1,657,125 |

The two columns use the same ten resets. Live trials pay for real
execution and communication. Assigned timing isolates the intervention
by imposing only the designated late returns and missed starts. It
cannot measure a runtime advantage. All outcomes concern simulation.

## Why the apparent rescue did not generalize

In the [exposed development case](DEVELOPMENT.md), A and B stopped
after 330 intervals. C, D and E completed 800. Restoration left five
later vetoes instead of three consecutive vetoes. Clearing left three.
Always cold left one. The comparison reproduced N121's full histories
for A, B and C. A [paced restoration pilot](evidence/pilot.json.gz)
also finished. Neither counts toward confirmation.

On the fresh reset in block 6, [A](evidence/panel/32.json.gz) and
[C](evidence/panel/33.json.gz) had exactly the original four timing
losses. Restoration changed the issued command at 228, the applied
torque and motion at 229, then the sensor at 230. Both finished with
the same later veto positions at 350, 352 and 353.

On the eight assigned disturbances, B, C and D entered the first
subsequent solve with matching physical histories, observations and
estimates. Clearing increased its iteration count in **all eight**.
Restoration reduced it twice, increased it twice and tied four times.
In block 9, B needed 175 iterations, C needed 200 and D needed 425.
The rejected reply had left a useful initialization by this measure.

Across the ten assigned histories B had 31 post-startup vetoes, C had
25, D had 28 and E had 27. The direction depended on the reset.
Clearing raised the count from one to six in block 2. No arm gained
a completion. A different veto pattern cannot establish improved
numerical conditioning.

## What stopped the live runs

![Measured tray services on each paired reset. At sole friction 0.65 with delays planned for 226 and 229, A and B stopped after 53 and 70 intervals. C, D and E finished.](services.svg)

The headings identify the planned release numbers. A tick mark means the
robot reached inspection. The [trial table](MEASUREMENTS.md#which-trials-completed)
also identifies runs with unplanned timing losses.

All eight [interruptions](MEASUREMENTS.md#eight-terminal-sequences)
ended in three consecutive timing losses. None ended in three
consecutive controller vetoes. All eight outcomes remain unresolved.
In the single block where C and D each beat B, B stopped 156 intervals
before the first prescribed delay. Both the win and the unmatched
prefix matter.

Compared with B, C won one paired trial and lost two. D and E each
won one and lost one. The [ten-block sensitivities](MEASUREMENTS.md#sensitivity-to-the-ten-blocks)
include the effects of individual blocks and missing outcomes.
Always cold is simpler than selective restoration, but it used about
76% more total solver iterations than A under assigned timing. It
earned no gain over B. The experiment leaves the defaults unchanged.

I next [measured the worker and receiver separately](../ricci_deadline/README.md).
Two schedules eliminated missed starts. Neither improved completion.
The remaining stops led to a right ankle constraint. N117's
physical qualification and its evidence requirements stay separate.

## Verification

All 34,865 live intervals replayed from reset. The independent schedule
pass matched both history and solver diagnostics for every assignment.
The [diagnostic pass](diagnostics.py) is a second computation on the
same inputs. It adds no new trial.

The [Ricci checks](REPRODUCE.md#recompute-the-histories) passed 263
tests, including 51 in N122. A first regression run exhausted local
temporary storage after acquisition. The successful run split the model
fixtures into separate groups and released temporary copies between
them. No enrolled trial was restarted. The [247 selected base tests](../ricci_research/README.md#verification-on-15-december-2026)
passed in the repository environment. These are software checks.

After the storage failure I [changed how long each test keeps its model](REPRODUCE.md#temporary-storage-for-the-tests).
The combined command passed 265 tests in one run. The two additional
checks cover cleanup after a partial capture and reproduction of both
figures from the retained evidence. No new trial entered the comparison.
