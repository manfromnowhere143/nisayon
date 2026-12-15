# Can the corrected UR5 inherit the placement evidence?

**Withhold the decision.** The public table measures the uncorrected robot.
It cannot establish where the corrected robot stopped after recovery or on
its next placement. The new record did reveal an error in Nisayon's account
of missing evidence. That error is corrected in `0bef6033`.

## What was inspected

The [intake](INTAKE.md) at `a0e0ddb4` fixed one table and the stopping rule
after reading the published summary and before opening the rows. Paul Jacobi's
[dataset description](https://github.com/pauljac7700/serial_robots_datasets/blob/cbfbcb35c0257297bb479ff371fc110b95f3ef3e/README.md)
describes laser-tracker measurements of a UR5 and reports aggregate results for
hybrid compensation. It identifies the released readings as uncorrected and
offers the data under MIT. This is an exposed, retrospective intake. There
is no enrolled owner or independently held confirmation set.

I checked the [one random-position table](https://github.com/pauljac7700/serial_robots_datasets/blob/cbfbcb35c0257297bb479ff371fc110b95f3ef3e/UR5/3D_UR5_uncalibrated_random_cleaned.csv).
The first range read yielded only 990 bytes and failed the blob identity check.
The complete 4,701 bytes matched Git blob `ed302f8a4e17ec1b63ca2e07e537383d67d8a05e`.
The [inventory](inventory.json) retains its SHA-256 and column names. No raw
measurements are redistributed. The 20 indices run from 0 through 19 with
13 populated fields per row. Six commanded joint angles accompany target
positions and measured-minus-target residuals in millimetres. Order alone
supplies neither reset state nor a sample clock.

No row identifies an active compensation revision or a corrected observation.
The table lacks a task frame tied to the fixture, an owner tolerance,
orientation, a calibrated uncertainty budget, repeated reference checks and a
recovery horizon. The upstream tracker is a plausible independent measurement
path. Its name cannot settle registration error or whether the compensation
and reference share a bias. No aggregate improvement can reconstruct those
missing observations. Even a lower mean could coexist with one unacceptable
placement. The same uncorrected rows admit a successful next corrected
placement and one outside tolerance. Neither outcome was measured here.

## A concrete error in the reader

A direct header and source check identified no policy images, simulation
clock or replay mode. The old inventory report attributed dropped images,
a simulated step calculation and documented open-loop replay to this
source. Those details belonged to a [specific RoboLab inspection](../../evaluation/EXTERNAL_RECORD_ROBOLAB.md).
The generic assessment now describes only what the supplied inventory
supports. It does not infer the reason for absence from a producer name.
Two [regression cases](../../../tests/evaluation/test_evaluation_external.py)
failed before the edit and passed after it.

The [comparison](explanations.json) covers this inventory, three representations
of one retained RoboLab example and one native record. All 70 obligation
statuses and gap codes matched, as did applicability and rejections. The
[UR5 result](assessment.json) has one measurable consistency check, ten
absent obligations and three inapplicable ones. `rejected=false` describes
the inventory's internal checks. `repair_comparison_applicable=false`
withholds use for a repair comparison.

```sh
uv run --frozen python -m nisayon.evaluation external docs/reviews/decision-2026-12-15/inventory.json --json
uv run --frozen pytest tests/evaluation/test_evaluation_external.py -ra
```

The retained JSON omits only `assessed_at`. The custodian read the fixed
inventory through `CheckContext.input` and also used the installed command.
All columns remain explicitly unmapped to per-step roles. No simulation
hook, applied effort or outcome predicate was added. No executable task
check, dependency transfer or check archive is justified until the missing
configuration and measurements exist.

## What changes the next comparison

* [GearArena](https://research.nvidia.com/labs/gear/gr00t-2/assets/gr00t2_whitepaper.pdf#page=65)
  matches arms by scene. [Active factor evaluation](https://arxiv.org/abs/2607.14439)
  selects informative configurations. [Regression selection for robots](https://home.mit.bme.hu/~micskeiz/papers/honfi-sdl-2017.pdf)
  already relates component changes to affected tests. Use the full rerun
  as a finite reference, a selector with the same dependency information
  and, if capture is the bottleneck, equal-budget active selection.
  [Information sufficiency](https://arxiv.org/abs/2308.09041) motivates
  keeping the two admissible next placements above. Selecting more old rows
  cannot distinguish them.
* [Update admission](https://arxiv.org/abs/2609.10873) and
  [ContinualDrive](https://arxiv.org/abs/2611.32529) make missed gains and
  the deployed reference relevant. Keep helpful changes, harmful changes,
  uncertain cases, old-task retention and next-operation outcomes separate.
  [Criteria exposure](https://arxiv.org/abs/2611.08318) motivates independent
  adjudication outside the development loop. The [OpenVLA-OFT setup](https://github.com/moojink/openvla-oft/blob/main/ALOHA.md)
  specifies several views and flags device sensitivity. Bind the actual setup
  at each capture. No physical drift magnitude is assumed.
* [ALTER](https://arxiv.org/abs/2612.16706) and [Kinex](https://arxiv.org/abs/2612.12448)
  appeared after the 3 December engineering cutoff. They motivate testing a
  capable agent with ordinary tools and recording adaptation cost. Their
  results supply no UR5 evidence. No algorithmic novelty or transfer claim
  follows.

For owner value, retain [all four arms](../../OWNER_COMPARISON.md#economic-intake-and-evaluator-extension--1-november-2026)
with equal information, access, budgets and deliverables. Compare native
tools plus agent, ordinary experiment management on top, frozen Nisayon,
and a single preregistered change. The [two-arm native pilot](NATIVE.md)
asks a narrower first-use question. It cannot settle the four-arm comparison.
The [existing cost calculation](headroom.json) returns `unresolved` for
twofold savings. Owner time, removable work and added work are unobserved
in every phase. The review used local compute and one small public file.
There was no purchase, paid inference, hardware run or enrollment. No
optimization follows from this intake.

## Smallest request to the record owner

For one of the listed targets, please supply a matched post-compensation
tracker record and its pre-change identifier, the actual applied revision,
fixture frame, calibration and error bound, and the acceptance tolerance.
Include the reset or recovery state and the next placement through the
required hold time. State which observations may be used and who has
already seen them.

One matched record could resolve eligibility or expose a counterexample.
It cannot replace the [fresh confirmation obligation](../../evaluation/CONFIRMATION_OBLIGATION.md)
or the separately selected untouched incident. This request has not been sent.
