# Can Ricci recover a rejected command in 20 ms?

15 December 2026 · N124 · Ricci Brain · G1 simulation

**PIQP recovered 12 of 12 rejected commands within the receiver
deadline. The robot completed the same six of eight tray services
as it did with fallback.** Continuing OSQP recovered six of 13
commands and finished the same six services. Using PIQP throughout
led to two falls.

Keep the existing OSQP controller and fallback. Neither selective
policy earned another test under the [frozen rule](PLAN.md). The
physical validation in N117 remains separate.

[Measured costs and interruptions](MEASUREMENTS.md) · [Controlled follow-up](FOLLOWUP.md) · [Reproduce](REPRODUCE.md)

## Why Ricci refused the command

In [three earlier stops](../ricci_deadline/FOLLOWUP.md), the last
nine calls returned six distinct quadratic programs. The optimizer
put the right ankle just beyond a lower bound. Its global primal test
allowed about 0.00328 in the original units. Ricci allowed 0.001 on
that row. Both checks were working as specified.

![The six right ankle errors ranged from 1.64 to 2.99 times the row tolerance. Each was below the global primal threshold.](ankle.svg)

The six [reconstructed problems](evidence/problems.json.gz) contain the
objective, constraints, tolerances, initialization and returned vectors.
All six met the nominal primal and dual residual thresholds. The pinned
solver also checks the duality gap. At trial 15, tick 348 the [gap](evidence/gap.json)
was 3.9042 against a nominal limit of 2.6757. The solver reached 2,000
iterations and reported *solved inaccurate* under its relaxed test.
The other five reported *solved* after unsuccessful polishing.
[Recomputing the gap](gap.py) from the original vectors reproduced
the printed value in every case.

I kept the 0.001 rad/s² ankle tolerance, objective and coupled
constraints intact.
The [conventional change](NUMERICS.md) allows one continuation of
OSQP for up to 300 iterations. It qualified three of the six earlier
solutions on status and row checks. The [existing PIQP adapter](../ricci_numerics04/numerical_solver.py)
qualified all six. The robot had yet to receive any of these alternatives.

## One observation, one problem, one deadline

The [worker](service.py) runs the policy once. If a finite OSQP
proposal fails a row check with valid sensors and enough time, the
[adapter](bridge.py) can solve the assembled problem once more.
The second answer faces the original controller, supervisor and receiver
checks. A qualifying solution becomes the next primal even when the
receiver later rejects delivery. The [state table](DESIGN.md) covers
each outcome. No acknowledgement clears or restores the vector.

The [development runs](MEASUREMENTS.md#development) recovered both
earlier stops when delivery times were fixed. Computing the alternative
and discarding it left both stops unchanged. I then froze the
[comparison](PLAN.md) and drew eight previously unused sensor seeds.
Each reset ran once with each policy. I balanced the order and assigned
one worker to each run. All arms ran without archive work.

## Eight paired resets

Only completion through setdown, withdrawal and inspection counts.
All four policies finished both ordinary services. Each entry below
is a complete simulated trial or the number of intervals at the stop.

| Block | Sole friction | Timing | A · OSQP | B · Continue OSQP | C · Retry with PIQP | D · PIQP throughout |
| ---: | ---: | --- | --- | --- | --- | --- |
| 0 | 0.60 | Ordinary | Complete | Complete | Complete | Complete |
| 1 | 0.65 | Delayed reply | Complete | Complete | Complete | Complete |
| 2 | 0.60 | Reduced budget | Complete | Complete | Complete | Fall 476 |
| 3 | 0.65 | Both | Complete | Complete | Complete | Complete |
| 4 | 0.65 | Ordinary | Complete | Complete | Complete | Complete |
| 5 | 0.60 | Delayed reply | Complete | Complete | Complete | Fall 462 |
| 6 | 0.65 | Reduced budget | Unresolved 80 | Unresolved 177 | Unresolved 350 | Complete |
| 7 | 0.60 | Both | Unresolved 26 | Unresolved 66 | Unresolved 112 | Unresolved 132 |
| **Finished** | | | **6/8** | **6/8** | **6/8** | **5/8** |

The [32 recorded runs](evidence/confirmation/index.json) reproduced
under their measured calendars. All seven unresolved runs ended with
three successive timing losses. Some stopped before the assigned
disturbance. The recorded clocks cannot identify a host cause.

| Comparison | Wins | Losses | Ties | Completion difference | Omit one reset | Allow unresolved motion either outcome |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B vs A, C vs A, C vs B | 0 | 0 | 8 | 0 pp | 0 pp | −25 to +25 pp |
| D vs each of A, B, C | 1 | 2 | 5 | −12.5 pp | −28.6 to 0 pp | −37.5 to 0 pp |

These are [paired sensitivity ranges](evidence/confirmation.json) in
percentage points. Eight resets give little precision. Agreement on
this panel cannot establish equivalence. The 20,281 control intervals
are observations within the trials.

## What changed the outcome?

Where the first applied retry matched a timely veto on the original
history, the original controller already finished. The simpler
continuation tied selective PIQP on the task. Fallback tied both
without needing a second solve.

The [follow-up](FOLLOWUP.md) isolated a risk when using PIQP throughout.
For each of the two measured falls, delivering one late reply on
time led to completion. Introducing that loss again reproduced the entire fall.
A, B and C finished with and without the same loss.

I then followed each fall back to the [left foot at landing](../ricci_warning/README.md).
Lowering its target by another 2 mm let D finish both services.
An immediate request and a warning at transfer changed the same
command. [Three timing stops](../ricci_warning/MEASUREMENTS.md#why-the-osqp-comparison-stopped)
left the comparison against A unresolved.
