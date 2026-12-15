# Did a warning buy time after a missed command?

15 December 2026 · N125 · Ricci Brain · G1 simulation · development only

**The warning and the immediate response saved the same two tray
services.** They asked for the correction at different times. Both
changed the torque on exactly the same job, when the left foot took
the load. Every subsequent command and observation matched.

In [the next comparison](../ricci_service/README.md#does-the-landing-decision-survive-a-smaller-step)
I halved the integration step. Block 2 still needed the correction.
Block 5 finished unaided. The two block 7 repairs disappeared. The
original measured results below retain their original resolution.

Those two falls belonged to full PIQP, the controller rejected in
[N124](../ricci_recovery/README.md). The retained OSQP controller
finished these resets with and without the missed command under
controlled timing. In the [measured comparison](MEASUREMENTS.md)
all three OSQP runs ended on timing losses. The [development rule](DEV.md)
required all three to finish. **I stopped before drawing fresh resets.
Keep OSQP, its fallback and N117 unchanged.**

![In both PIQP cases, the command changed at the same time under either response and the robot finished. The three OSQP runs stopped before inspection.](../../docs/reviews/progress-2026-12-15/ricci.svg)

On block 5 the immediate rule asked at job 32. The warning came at
366. Both requests depended on the same landing estimate. The first
changed command reached the joints at 367. The [marks on the chart](../../docs/reviews/progress-2026-12-15/README.md#when-did-the-correction-reach-the-joints)
show that first application, one interval after selection.

## What changed at the foot?

I reproduced the [two falls and their successful counterparts](../ricci_recovery/FOLLOWUP.md),
then checked the third exposed reset. On block 7, full PIQP fell even
when every reply arrived on time. The original live block 7 stopped
after 132 intervals. Its outcome remains unresolved.

The [policy](../ricci_brain01/ricci_brain/policy.py) waits for three
consecutive reliable left-foot readings above 20 N before fixing its
landing target. Call the first estimated task time at or beyond 6 s
**T**. On these four falls the target had just been fixed. The next
part of the movement shifts weight back toward the left foot.

| Full PIQP | Late job | T | Left load at T | First unreliable job | Unreliable in 50 | Bank alarm | Fall sample |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Block 2 | 325 | 382 | 31.54 N | 384 | 48 | 461 | 476 |
| Block 5 | 31 | 366 | 24.29 N | 368 | 45 | 449 | 462 |
| Block 7 | 31 | 382 | 32.23 N | 385 | 44 | 462 | 477 |
| Block 7 | none | 382 | 32.23 N | 385 | 44 | 463 | 476 |

In every unreliable packet in these windows the load was too low
for the [estimator](../ricci_brain01/ricci_brain/estimator.py) to test
the velocity innovation. No large innovation had to be rejected.
The [bank](../ricci_brain01/ricci_brain/belief.py) skips that residual
when it has no test statistic. The [solver](../ricci_brain01/ricci_brain/control.py)
drops the stance equality, retains a tracking cost and bounds that
foot's point forces at zero while the transfer continues. All 20
successful original histories kept reliable left support in the same
50-job window. [Trace checks](evidence/mechanism.json)

A large sustained wrench error did not separate the falls. Over the
50 jobs from T, each fall's median left force discrepancy was
3.72–3.84 N and its median moment discrepancy was 0.18–0.24 N m.
The corresponding ranges on completions were 5.24–6.10 N and
0.27–0.34 N m. Both prediction and measurement can be small on an
unloaded foot. The **new** left load forecast at T was low on the
falls (0–1.64 N, rounded). It arrives after the decision for that
solve. The [alignment checks](REPRODUCE.md#matching-a-wrench-to-a-command)
exclude unexecuted predictions.

## Where an action worked

I tested [three changes](WINDOWS.md) to the existing references.
**Seat** requests an extra 2 mm down at the left foot, **Search**
continues the downward search up to 7 mm, and **Lower** lowers the
hand targets over 350 ms. None sets a force or moves the simulated
body directly. A foot request made early waits for the landing target.

The cells list **every request job that finished the whole task** on
the sampled grid. A dash means no successful sample. Each D row used
11 request times per action. In the three A controls the action was
requested only on the next job after the loss.

| Original case | Seat | Search | Lower |
| --- | --- | --- | --- |
| D, block 2 late | 326, 382 | — | 326 |
| D, block 5 late | 32, 366 | — | — |
| D, block 7 late | 383 | 32, 382, 383 | — |
| D, block 7 timely | 383, 386 | 32, 382, 383 | — |
| A, immediate after loss | 3/3 | 3/3 | 1/3 |

Seat reached all three delayed D cases somewhere on the grid and
kept all three A controls. Five Lower branches missed the lift
requirement without falling. Of [141 branches](evidence/windows/plan.json)
21 completed, 115 fell and five failed the lift. Two branches also
violated penetration. These counts describe the chosen grid. No
interval between samples is guaranteed to work.

![First delivered foot loads where support decisions differ. At transfer wins blocks 2 and 5. Waiting 20 ms wins block 7.](load.svg)

The [paired replays](evidence/response.json) compare Seat at T and
one job later. In blocks 2 and 5 the first affected observation
arrived at T + 2. Acting at T kept the measured load above 5 N and
the left foot in stance for all 50 jobs. Waiting left the previous
command in effect for that sample. Once reliability is lost the
load threshold for reentry rises to 20 N.

In delayed block 7 both branches lost support twice. Their first
different support decisions came at T + 7. The later request
retained contact at 5.12 N. The earlier one lost it at 4.76 N.
On the timely counterpart, job 383 worked, 385 failed and 386
worked. This supports a timing-sensitive interaction between the
reference, contact and estimator. The experiment changed the reference
alone and cannot isolate the effect of the estimator threshold.

## What the controller could tell

The worker can infer a lost acceptable reply from its own preceding
reply and the receiver's fallback count at the very next dispatch.
An intervening gap leaves the cause unknown. Every warning below
requires that evidence. I kept Seat fixed and compared the
[seven policies](WARNINGS.md) on the original 24 histories.

| Request rule | Complete | Delayed D repaired | Unnecessary requests | Missed opportunities |
| --- | ---: | ---: | ---: | ---: |
| Unchanged | 20/24 | 0/3 | 0/9 | 3/3 |
| Immediate | 22/24 | 2/3 | 9/9 | 1/3 |
| Existing bank alarm | 20/24 | 0/3 | 0/9 | 3/3 |
| Loss of support | 20/24 | 0/3 | 0/9 | 3/3 |
| Repeated tilt, rate or load check | 22/24 | 2/3 | 9/9 | 1/3 |
| Single check at T | 22/24 | 2/3 | 0/9 | 1/3 |
| Roll rate change at T | 22/24 | 2/3 | 1/9 | 1/3 |

A request is unnecessary if unchanged behavior completed after the
loss. A missed opportunity requires a successful Seat branch on the
same delayed history. The timely block 7 fall supplies no missed
reply and is outside both denominators. No rule lost an original
completion. Every rule missed delayed block 7. [All assignments](evidence/comparison/result.json)

At T only the horizontal angular speed crossed the single check's
threshold on the three delayed D cases. All nine harmless misses
were on A, B or C. This split confounds controller choice with risk.
The thresholds were chosen after exposure. These are three resets
with shared histories, far too little evidence for calibrated warning
rates. [Measured timing and decision](MEASUREMENTS.md) ·
[Reproduction and sources](REPRODUCE.md)
