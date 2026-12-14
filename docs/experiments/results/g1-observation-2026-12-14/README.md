# When would another drive reading settle the task?

14 December 2026 · G1 in MuJoCo · Exposed development conditions

In [two tray runs](../g1-latch-2026-12-14/README.md), a command and
three exact summaries of lost drive were identical. The robot fell
in one run and finished the task in the other. I wanted to know
whether the recorder could supply the missing distinction.

**At a marker bound of ±1 ms, the first useful reading moved from
5 ms to 7 ms.** At ±1,000,001 ns, even the complete eight-reading
word `10011100` can describe either outcome. This is a consequence
of the specified slot model, clock and observation schedule. The
timing uncertainty was constructed. No physical sensor was tested.

[Install the reader](../../../../examples/qualification/g1_observation/README.md) ·
[Check the candidate and costs](INSTALL.md) ·
[Inspect the clock witnesses](comparison.json) ·
[Review the acquisition design](DESIGN.md) ·
[Open the supplementary packet](balance.nisayon.zip)

## Check one record first

From a source checkout, with Python 3.12 or 3.13, review the
[7,493-byte packet](pair.nisayon.zip) using only the standard library.

```sh
PYTHONPATH=src python3 -S -m nisayon.instrumentation.drive inspect \
  docs/experiments/results/g1-observation-2026-12-14/pair.nisayon.zip \
  --sha256 b316d9d7cc8abfadd08dd07e9c2a71815a7685abd18ed86f25e00095afb7a263
```

Expect `unresolved`, both loss histories, and slot 2 as the first
distinguishing sample under exact calibration. The installed walkthrough
varies the clock bounds on that same evidence.

## What can be decided from one hold?

I fixed the 220 g reset, actuator command at interval 333, G1 plant,
policy, subsequent service trace, solver, integration and evaluation
from the [retry packet](../g1-latch-2026-12-14/retry.nisayon.zip).
The [task rule](../../../../src/nisayon/engine/contact_rules.py)
checks lift, clearance, travel, setdown, joint and body limits, release,
parking and inspection. The question concerns the record through
the hold. A trustworthy later observation of the task can supply
different evidence.

- **W** consists of every common binary interruption on ten 2 ms
  slots, numbered 0–9. Both ends are known powered in this study.
  That leaves 256 histories. Each slot is constant and includes
  its left edge only. A claim about the whole slot needs this premise.
- **L** maps a history to the set of possible received records. A
  sample records applied torque at its capture instant. A receipt or
  command is insufficient. Preserve every erasure, each separately
  sourced exact summary if available, one shared affine clock, the
  per-capture jitter bound and a total allowance for wrong binary readings.
- **y** is the partial table of 19 checked original outcomes at 2 ms.
  It has 17 completions and two rejections. The [extractor](../../../../examples/qualification/g1_observation/extract.py)
  first runs the historical task reader. It binds the table to that
  context and each row to its compressed source member. It derives
  measurements from force samples, never from a proposed fault or
  verdict. The other 237 histories have no label.
- **W(r)** contains all histories whose observation sets contain the
  received record. Empty means invalid. A decision requires a label
  for every member and unanimous support or rejection. Mixed, absent
  or unresolved labels leave the task unresolved. If the measurement
  assumptions fail, the reader reports the obstacle without treating
  an unavailable model as an empty set.

The [installed API](../../../../src/nisayon/instrumentation/drive.py)
requires separately pinned contract and capture bytes. The capture
also names the source recording. The observation is signed integer
torque in µN·m at motor 7. The bands here are ±1 around zero and
−44,129,611. They encode simulator rounding only. One axis is
informative because the change acts on every direct drive together.
I cannot infer faults on unrelated axes from that motor.

The historical count, sum and squared sum are retrospective exact
calculations on the checked drive trace. They are available only in
the declared historical mode. The ordered comparison omits all three.
With neither measurements nor summaries, 256 histories remain possible.
If an entire channel fails, both the measurement and claims that rely
on it require reassessment.

## Why the clock changes the answer

The two marker events nominally coincide at 0 and 20 ms on both
clocks. Each target bound has half-width w. Relative to nominal time
the offset is affine, with a slope error of at most 100 parts per
million. There is one fit for a whole explanation. Different
explanations can have different fits. The observations are nominally
at 3, 5, 7, 9, 11, 13, 15 and 17 ms. Source jitter is zero in the table.

| Lost drive slots | Exact summaries | Outcome |
| --- | --- | --- |
| A · 1, 2, 5, 6, 7 | 5, 21, 115 | Fell at sample 454 |
| B · 1, 3, 4, 5, 8 | 5, 21, 115 | Completed |

The exact summaries leave only A and B. Below 1 ms every possible
clock maps the 5 ms reading into slot 2. At equality it can reach
slot 3. A can then give the same zero reading as B. At 7 ms,
the possible slots are 3 and 4. **A powers both and B loses both.**
A reading at 13 ms also suffices. This is a choice of measurement
within this pair. At the same bound, the other opposed pair needs
5 or 11 ms. A task-specific choice can depend on the received summaries.

Here is a direct construction for the next nanosecond. Shift all of
A's samples forward by 1 ms. For B, at nominal time t expressed in
milliseconds, use offset `−1,000,000 + (6 − t)/20` nanoseconds.
Its endpoint errors are −999,999.7 and −1,000,000.7 ns. The rate
error is −0.05 ppm. Both clocks meet the wider bounds.

| Observation time in ms | 3 | 5 | 7 | 9 | 11 | 13 | 15 | 17 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A slot | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
| B slot | 1 | 2 | 2 | 3 | 4 | 5 | 6 | 7 |
| Received loss bit in either case | 1 | 0 | 0 | 1 | 1 | 1 | 0 | 0 |

Any subset of this word also agrees. A new reading on the same eight
positions cannot guarantee a distinction. The [retained result](comparison.json)
includes feasible clocks, both masks and a second collision for
trials 17 and 18. These words are mathematical witnesses constructed
from the observed histories. They are separate from the nominal
recordings scored below.

For real-valued bounds just above 1 ms, the negative slope in the
construction can be reduced by any positive factor small enough to
fit the new excess. The slot assignments persist. This proves the
boundary for **the availability of a separating subset for A and B**
with the exact summaries, two markers, specified drift, zero jitter
and zero inversions. No universal logging threshold follows. Without
drift a different boundary applies. With even 1 ns of independent
source jitter and a marker bound of 999,999 ns, a common offset
of +999,999 ns permits all 256 patterns of current versus next slot
assignments. These assumptions matter at equality.

### How to check the calculation

The [engine](../../../../src/nisayon/engine/drive_observation.py)
intersects the existing [calibration region](../../../../src/nisayon/instrumentation/clocks.py)
with each possible slot choice in sequence. A sample at x with
source jitter j can reach slot [l, u) under clock f exactly when
`f(x+j) ≥ l` and `f(x−j) < u`. The fitted rate is positive.
Source windows must be strictly ordered. The implementation clips
the closures using rational arithmetic and checks every strict
inequality at the final vertex mean. If a strict constraint is
attainable anywhere on the closed cell, at least one vertex satisfies
it strictly. Their mean therefore satisfies all attainable strict
constraints together. This also handles segments and isolated points.
No clock is discarded to pull a sample back into the modeled hold.

The report lists compatible histories and feasible slot sequences,
one witness clock per sequence and all matching masks. Bit k of a
mask means loss at k. Rate and offset are rational numbers relative
to the two reported clock origins. To check more than one missing
sample, the reader enumerates possible **complete received words**
under each surviving explanation and spends the inversion allowance
once over the whole word. It tests subsets of missing positions in
order of size until the two outcome projections are disjoint.
An intersection on all positions gives a common word. This is a
minimum fixed subset for the declared schedule and binary error model.
It assumes those readings can actually be obtained. A separate field
names a minimum ideal, synchronized set of true slots. When a label
is missing neither field promises that measuring drive will supply it.

The [conventional monitor](../../../../examples/qualification/g1_observation/compare.py)
sweeps intersections of offset lines as a function of rate for this
two-marker design. It checks the crossings, endpoints and open cells,
then enumerates 256 ordinary bit masks. It shares the input table
and calibration assumptions. It uses no production polygon operations.
Both implementations agreed on all 209 comparisons of schedules,
compatible masks and decisions. They also agreed on the contradiction,
missing observations, wrong context and opposed examples. These are
two calculations by the same project.

## Matched results

Each row reuses the same 19 exposed binary captures. For time
uncertainty I widened the admitted errors around their fixed nominal
timestamps. I did not substitute the synthetic collision for a measured
record. One erasure removes slot 2. One inversion flips that reading
and permits one arbitrary error. Each condition always retains the
two powered endpoints. The two timing markers and eight nominal
positions are common metadata.

| Input | Clock schedules | Support / reject / unresolved | Missed completions / 17 | Unresolved falls / 2 | Capture bytes | Conventional / reader ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Command and three historical summaries | 1 | 15 / 0 / 4 | 2 | 2 | 20,737 | 8.86 / 38.76 |
| Summaries and one reading at 5 ms | 1 | 17 / 2 / 0 | 0 | 0 | 20,760 | 8.70 / 37.31 |
| Same, ±999,999 ns | 1 | 17 / 2 / 0 | 0 | 0 | 20,760 | 18.71 / 51.96 |
| Same, ±1,000,000 ns | 2 | 16 / 1 / 2 | 1 | 1 | 20,760 | 9.73 / 83.51 |
| Eight readings, no summaries | 1 | 17 / 2 / 0 | 0 | 0 | 12,800 | 18.03 / 34.45 |
| Eight positions, one erased | 1 | 0 / 0 / 19 | 17 | 2 | 12,777 | 14.98 / 31.14 |
| Eight readings, one inverted | 1 | 0 / 0 / 19 | 17 | 2 | 12,773 | 14.12 / 29.77 |
| Eight readings, ±1,000,000 ns | 2 | 11 / 1 / 7 | 6 | 1 | 12,800 | 21.19 / 88.47 |
| Eight readings, ±1,000,001 ns | 31 | 0 / 0 / 19 | 17 | 2 | 12,800 | 264.92 / 688.89 |
| Eight readings, ±2 ms | 31 | 0 / 0 / 19 | 17 | 2 | 12,800 | 231.64 / 676.49 |
| Eight readings, ±2 ms and rate fixed | 3 | 6 / 1 / 12 | 11 | 1 | 12,800 | 25.34 / 115.79 |

Every row had zero invalid captures out of 19, zero false supports
out of two falls and zero false rejections out of 17 completions.
Missed completions include abstentions. The separate deliberately
contradictory capture was invalid. Neither rejecting everything nor
abstaining on all records would preserve the useful decisions.
These are repeated reviews of a single development frame. They yield
no estimate of reliability in future runs.

At ±2 ms enforcing a common clock reduced the total number of compatible
histories across the 19 records from 1,897 to 313 compared with
independently assigning each sample its own time. **Neither analysis
decided a single record.** Assuming a fixed rate would decide seven.
Use that assumption only with supporting evidence.

The conventional monitor ran faster in all eleven rows. It starts
with parsed, applicable inputs and shares one clock enumeration for
the nineteen records. The reader checks pinned bytes, recalculates
calibration, retains witnesses and prepares measurement advice per
record. The measured totals were 636.22 and 1,876.56 ms. They cover
different amounts of validation and reporting. Input preparation
took another 4.26 ms across all rows. These single local measurements
include concurrent test activity. No speed advantage or complete-cost
comparison follows. JSON byte counts include provenance and null
placeholders, excluding the shared contract of 4,078–4,083 bytes.
For a new recorder I prefer the ordered eight-bit interior mask to
the previous eighteen-bit summaries when accurate slot logging is
available. Both need a trustworthy observation of actual application.

## Eleven additional simulations

I [fixed the conditions](DESIGN.md) before running
[the acquisition code](../../../../examples/qualification/g1_observation/run.py)
at revision `a6df8a889b3c716fbd27a1c6592b56ac5cd894b7`. The G1 used
MuJoCo 3.3.2, the existing locked solver environment and an imposed
service history. Each trial started from reset and recomputed the
downstream dynamics, contacts, observations and actions. I changed
the direct drive gain on both patterns. Complete loss used the original
group switch. No physical device was involved.

| Common loss in selected slots | A | B | Binary reader |
| --- | --- | --- | --- |
| None, one shared control | Completed | Same control | Supported |
| 25%, 50%, 75%, 87.5% | Four completions | Four completions | All eight unresolved |
| 100% | Fell at 454 | Completed | Rejected / supported |

No new fall appeared at the four partial levels. In A at full loss
joint excursion exceeded the limit at 443 and tilt at 449. The three
binary controls reproduced their previous task signals, hashes and
applications. Across the eleven recorded force traces the closest
opposed pair in maximum absolute difference was A at 87.5% and A at
100%, separated by 5,516,201 µN·m after rounding. This describes these
traces only. It supplies no task labels between those levels.

I computed motor 7's applied torque separately as the mass row times
acceleration, plus bias, minus passive and constraint contributions.
This [observer](../../../../examples/qualification/g1_observation/balance.py)
requires the verified direct transmission and zero additional applied
load. It reads no command, group flag or actuator force to reconstruct
the value. All 110 estimates agreed with direct simulated drive after
rounding to µN·m. The largest absolute difference was
2.14 × 10⁻¹⁴ N·m or less. Both signals depend on the same model and
clock. Marking that shared source failed left both unresolved.
The [MuJoCo equations](https://mujoco.readthedocs.io/en/3.3.2/computation/index.html)
and [implementation](https://github.com/google-deepmind/mujoco/blob/3.3.2/src/engine/engine_forward.c#L505-L512)
explain the relationship. This agreement still needs an independent
instrument on the target.

The [archived packet](balance.nisayon.zip) is 6,986,096 bytes with
SHA-256 `204f77a128042687524e772b6ecb4176e408b454f7151630670906a93f04f01d`.
All 11 assigned attempts finished, with 84,540 integration steps,
no replacement trials and 19 host budget misses. Acquisition took
91.382 s including 3.957 s of trial setup, 70.368 s on task, 8.089 s
parking and 7.317 s inspecting. CPU time overlapped at 81.081 s.
Export took 4.173 s and review 3.628 s. The original nineteen runs
had already cost 129.17 s to acquire. Offline verification and input
preparation from those archives took 3.313 s for the historical packet
and 4.487 s for the supplement, including its control check. Those
reads overlap in scope. Attribution of incremental sensor cost,
operator effort, model charges, owner integration and target costs
remains unavailable.

## Reproduce and challenge

Use the [installed walkthrough](../../../../examples/qualification/g1_observation/README.md)
for a single packet. The following source commands verify both
archives and run the comparison without importing the simulator.

```sh
uv run --frozen python -m examples.qualification.g1_observation.compare
uv run --frozen python -m examples.qualification.g1_observation.balance
uv run --frozen pytest tests/engine/test_drive_observation.py tests/engine/test_actuation.py
```

To collect a new development supplement, first follow the
[native environment and model license](../../../../examples/qualification/g1_latch/README.md).
Use a new directory. The export embeds new timing and run identities.

```sh
OUT=$(mktemp -d)
export PYTHONPATH="$PWD:$PWD/src:$PWD/experiments/ricci_brain01"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
PY="$PWD/experiments/ricci_numerics04/native/.venv/bin/python"
"$PY" -m examples.qualification.g1_observation.run "$OUT/observed"
"$PY" -m examples.qualification.g1_observation.balance --export "$OUT/observed" "$OUT/balance.nisayon.zip"
```

The [original result](../g1-latch-2026-12-14/README.md) remains limited
to exposed histories. The 15/16 split survived changing only interval
333 from 2 ms to 1 ms and 0.5 ms. The second split disappeared.
Neither appeared at the adjacent intervals. No numerical setting
borrows another's labels. There is no global convergence or
held-out confirmation claim.

## What the result adds

The abstracts on [monitoring under uncertain observations](https://arxiv.org/abs/2207.05678)
and [discrete-event diagnosis](https://ijcai.org/proceedings/2016/183)
already address reasoning with incomplete observations.
[Task-relative sufficiency](https://arxiv.org/abs/2308.09041)
also has a formal literature. I used these as conceptual precedents.
The result here is a checkable separation and a collision on a named
simulation, with an instrument specification another engineer can test.

The abstracts on [doubly robust policy evaluation](https://proceedings.mlr.press/v48/jiang16.html)
and [confidence sequences](https://arxiv.org/abs/1810.08240)
concern estimation and sampling uncertainty. I made no sampling
assumption that could dismiss a compatible history. An
[ordinary dependency cache](https://doc.dvc.org/command-reference/repro)
can avoid repeating unchanged work. It cannot establish how an
unmeasured actuator behaved. The [owner protocol](../../../OWNER_COMPARISON.md)
therefore gives ordinary tools and caching to the comparison arms.

The next useful capture needs an external applied-effort reference,
shared events bracketing the hold, measured rate and jitter, evidence
about between-read changes and a failure case where the reporting
path is unavailable. Test the [physical interfaces](../../../engineering/PHYSICAL_INTERFACES.md)
before transferring a decision. The separate [pad pilot](../../../engineering/BRAUDE_PILOT.md)
still starts with measurement repeatability. Neither gate has physical
measurements in this study.
