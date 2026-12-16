# Reading the evidence map

**15 December 2026.** The [map](evidence.svg) links each investigation to a
specific unanswered question. The rows come from separate experiments.
[The full workstream index](../../STATE_OF_NISAYON.md) includes native
LongWAM execution, the laboratory, Ricci controls, EDPI, calibration,
external engineering and the scopes of the software releases.

The [receiver follow-up](../../../experiments/ricci_service/README.md)
returns to the three interrupted OSQP histories in the map. Both
measured pairs on the exposed reset finished. The [new timeline](../../../experiments/ricci_service/receiver.svg)
shows why the fallback was available despite the late replies. At a
finer physics step only one of the four controlled landing repairs
still made the difference between a fall and a complete service.

**16 December.** In the [next experiment](../../../experiments/ricci_receiver/README.md)
the receiver could prepare a fallback while the driver waited. The
[45 measured attempts](../../../experiments/ricci_receiver/availability.svg)
separate readiness at one release from completion with a command at every
deadline. The controller stayed unchanged.

The [next sample](../../../experiments/ricci_schedule/timing.svg)
was sometimes in the simulation queue before a forced stall.
[Timing the read](../../../experiments/ricci_schedule/README.md)
showed why a fresh command still arrived late. Both schedules missed
the following slot in all three deliberate holds.

| Question | Source and limit |
|---|---|
| Did a learned policy transfer? | [A1](../../experiments/results/a1-runtime-001/README.md) completed one task against a requirement of eight in ten. [B2](../../experiments/results/b2-semantic-transfer-001/README.md) repaired a different policy on one runtime. |
| Did the next operation work? | [Two slider changes](../../experiments/results/succession-2026-12-13/README.md) advanced. In a separate [G1 confirmation](../../experiments/results/contact-transition-2026-12-14/README.md), contact remained after placement. |
| Did the warning save a tray service? | A [2 mm correction](../../../experiments/ricci_warning/README.md) saved two full PIQP services. An immediate request saved the same two. [All three OSQP attempts](#when-did-the-correction-reach-the-joints) stopped on timing losses. |
| Could one reading resolve the outcome? | At ±1 ms, a sample at 5 ms was ambiguous and one at 7 ms distinguished the histories for the [simulated recorder](../../experiments/results/g1-observation-2026-12-14/README.md) under its specified clock law. |
| Were the unobserved labels safe to keep? | [N115](../verification-2026-12-15/README.md) found six unobserved early losses in the archive. A seventh was already visible in the required block. |
| Can we infer future performance? | [N116](../paired-2026-12-15/README.md) measured operating characteristics under specified laws. Real reset independence needs its own evidence. |
| What would change an external decision? | The [UR5 tracker readings](../decision-2026-12-15/EXTERNAL.md) precede compensation. The [workflow comparison](../../OWNER_COMPARISON.md) still needs an owner. |

## When did the correction reach the joints?

A [second solve](../../../experiments/ricci_recovery/README.md) brought
twelve rejected commands inside the deadline. The original fallback
finished the same six of eight services. But replacing the solver
throughout the task exposed two falls. I could [reproduce each one](../../../experiments/ricci_recovery/FOLLOWUP.md)
by delaying a single reply. That gave me two places to test a change
to the way the left foot landed.

![The original PIQP attempts fell after 476 and 462 intervals. Both responses finished both services. Timing losses stopped the three OSQP attempts after 39, 378 and 340 intervals.](ricci.svg)

Each bar is one measured attempt. In block 5, the immediate rule
requested the lower target at job 32. The warning waited until job
366. Both rules had to wait for the same landing position. The marks
line up at job 367, when the simulator first applied the changed
command. The two histories then matched through inspection.
[Read the nine records in execution order](../../../experiments/ricci_warning/MEASUREMENTS.md).

The [foot loads](../../../experiments/ricci_warning/README.md#where-an-action-worked)
explain why 20 ms mattered once a landing target existed. Waiting
one interval lost both recoveries. On a third reset under controlled
timing, waiting was the only successful choice on the sampled grid.
The original OSQP controller finished all three resets under that
schedule. Its interrupted measured runs leave the benefit over
OSQP unresolved. No new resets were drawn.

## Paired lifts

Read the tiles in [the Lift plot](probe.svg) down each column from left
to right. The [recorded order](../verification-2026-12-15/frame.json)
starts with the mandatory 32. The figure moves that whole block to the
right to keep all 88 archive resets together. The first eight archive
blocks were 18, 76, 64, 69, 22, 88, 92 and 58. Seven succeeded early
in both versions. On one reset both missed the early requirement.

| Part of panel | Both early | Neither early | Lost early lift | Gained early lift |
|---|---:|---:|---:|---:|
| Eight sampled | 7 | 1 | 0 | 0 |
| Other 80 | 68 | 6 | 6 | 0 |
| Required 32 | 26 | 5 | 1 | 0 |
| All 120 | 101 | 12 | 7 | 0 |

The six unobserved losses were blocks 83, 55, 36, 37, 41 and 84 in
inspection order. The seventh was block 100. For each matched start
and seed the plot uses the first 50 post-step heights in the
[public capture](../verification-2026-12-15/development/rows.jsonl.gz).
The predicate is strictly greater than 0.84 m at least once. Compare
`base` with `normalization-1`. The [procedure](../../../src/nisayon/verification/frame.py)
also checked three other endpoints.

## Rate decisions

[The plot](rates.svg) shows the four good-change models in the
[operating table](../paired-2026-12-15/paths.json). Each row uses 100,000
paths. The target success probability is 0.97 and all three true retained
differences are zero. The shared case copies the retained endpoint within
each independent pair. It does not repeat pairs. The red line marks 80%
correct. Holds and false rejections count against that requirement.
The unresolved fraction omits false rejections, so it need not equal
one minus the accepted fraction.

The fixed rule waits for 300 pairs unless a monitor intervenes. Forced
stopping checks for a determined terminal vote every ten pairs. The group
rule tests at 100, 200 and 300. Betting can stop after any pair. All
methods include monitor holds. The last column divides total pairs
consumed across **all** paths by the number of correct decisions. This
can exceed 300. The [full comparison](../paired-2026-12-15/README.md#comparing-the-procedures-at-300-pairs)
also includes harmful changes, boundary tests and an invalid reset control.

## How close was the fixed test to a limit?

The [upper bounds](ceilings.svg) use the [analytical follow-up](../paired-limits-2026-12-15/README.md)
to N116. The dots are observed frequencies. The vertical marks bound
the true probability of approval for any test that controls the same
composite null using only those 300 independent pairs. Each bound rounds
up to a thousandth of a percentage point. The space between the dot and
the mark does not establish that a better test exists.

| Retained disagreement | Necessary pairs for 80% under the independent law | Sufficient example for a good change |
|---|---:|---:|
| 6% | 247 | 290 |
| 12% | 454 | 520 |
| 18% | 668 | 750 |

The [additional sizes](../paired-limits-2026-12-15/bounds.json) were
examined after N116. Only the 750 calculation also covers the harmful
models. The [original planning grid](../paired-2026-12-15/protocol.json)
determined the earlier examples of 300, 600 and 900. Neither grid gives
the minimum or a physical deployment budget.

## Verify the plots

From the repository root with Python 3.12, run

```sh
python3 docs/reviews/progress-2026-12-15/figures.py --check
```

The [script](figures.py) checks the archive digest against N116, matches
the starts and checks the digest of the [nine measured Ricci attempts](../../../experiments/ricci_warning/evidence/development.json).
It rebuilds four plots in memory and compares their bytes.
Without `--check` it writes the four quantitative SVG files. The overview is an authored
summary of the linked source records. To recompute the statistical tables,
use the [research replay commands](../../../README.md#replay-the-fixed-panel-and-paired-tests).
