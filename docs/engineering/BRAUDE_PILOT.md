# Physical pilot: qualify the measurement first

The proposed reversible gripper-pad study begins by testing whether the measurement
process can distinguish a pad effect from repeated-grasp variation. No physical
result is established by the current offline instrumentation or native simulation.
The actual hardware, permitted acquisition, calibration and measurement limits
must be recorded before applying this protocol.

## Immediate priorities

1. Record the actual robot/gripper/firmware, current control program and reset
   procedure. Resolve pad mounting, material, geometry and restoration. Record
   camera/reference instruments and permitted acquisition. Do not infer a tactile
   sensor, calibrated force channel or network access from a gripper model name.
2. Establish independent measurement repeatability under unchanged pads. Specify
   the smallest meaningful displacement/task difference and the uncertainty
   budget before choosing a pose or slip method. Preserve raw video/telemetry and
   the result of every attempted repetition, including censored/invalid attempts.
3. Compare the pad intervention with same-pad/sham reinstallation and restoration
   controls where the supervised setup permits them. Keep object, trajectory,
   commanded speed/force, mounting and reset conditions explicit. Randomize or
   counterbalance permitted order within blocks; record carryover and wear.
4. Use the bounded session for feasibility and effect/variance estimation. A null
   or unresolved result is useful. It does not justify tuning thresholds until an
   effect appears, declaring the full study powered, or adding an unnecessary
   perception/control stack.

No unmeasured sample count, force, velocity or tolerance is prescribed here.
Those numbers require the actual measurement requirement and supervised setup.
If observability cannot be established in the session, retain the result and the
minimum missing measurement rather than asserting a pad effect.

## After the pilot supports a full study

Freeze the physical configuration family, relevant dependencies, decision rule,
measurement uncertainty, reset/carryover handling, sampling and stopping rule.
Expose to each selector only its permitted prior evidence. Compare full rerun,
competent dependency/coverage/cheapest selection and an appropriate contemporary
active-evaluation method. An ARFE-style surrogate is a serious candidate when its
factor model can be trained and checked; it is not an established advantage here.

The full-suite comparator is an empirical decision under a frozen protocol, not
omniscient ground truth. Preserve its uncertainty and invalid trials. Keep the
selector blind to withheld full-suite answers during selection. Report false
acceptance, missed regressions, decision disagreement and unresolved cases before
claiming savings. Include setup, instrumentation, calibration, selection, resets,
operator time, compute, verification and recovery. Fresh confirmation remains
separate from pilot/model-fitting data.

## Prepare offline now

The [acquisition packet](../../examples/qualification/pad_pilot/README.md)
records the registered axis, independent standard, uncertainty contributions,
unchanged repetitions and installation blocks. Run
`uv run --frozen python -m examples.qualification.pad_pilot.review`.
The blank packet returns unresolved. It keeps supervised setdown and
restoration separate from the [simulated G1 task](../experiments/results/contact-transition-2026-12-14/README.md).

The [repeatability audit](MEASUREMENT_REPEATABILITY.md) now checks planned readings
against a stable independent reference, preserving unavailable attempts and shared
reference uncertainty. Use it to check the measurement process before attributing
variation to the pads. It needs actual calibrated inputs and operator-chosen
limits; the retained example is constructed software data.

The installed package can audit an existing numeric vendor capture without opening
a socket or changing a controller:

```sh
python -m nisayon.instrumentation capture.csv \
  --period-ns 8000000 --tolerance-ns 100 \
  --require-field actual_q_0 --out capture-review.json
```

These example timing values exercise the software; they are not a Braude timing
specification. Choose the period/tolerance from the frozen capture requirement.
Exit 0 means the retained numeric prefix met that interval contract; capture
completeness and physical decision remain unresolved. Exit 1 reports malformed
capture or measured interval violations. Exit 2 reports invocation/output failure.
The new file cannot overwrite the source or an earlier report.

## Demonstration scope

The question is whether changing the pad changes a measurable task property,
and then which previous validation remains applicable. Start with the reversible
physical change and the independent measurement, not a selector performance claim.

The retained software demonstration has four vendor-writer controls: an ordinary
numeric capture, a timing gap, a clock reset and a nonfinite measurement. The
adapter distinguishes them and preserves unresolved capture completeness and
physical outcome. The clock estimator is checked against a separate exact solver;
the evidence engine re-executes affected checks and always invokes confirmation.
These are executable software results, not completed Braude trials.

The immediate deliverable from the lab is a retained repeatability/observability
packet, including adverse or inconclusive outcomes. A defensible later contribution
would be measured test-cost savings with controlled decision errors after a hardware
change. That contribution is still an experimental target. The 2026 comparator
register and the preserved selector symmetry result prevent a novelty claim from
being inferred merely from a working interface.

Use the [interfaces](PHYSICAL_INTERFACES.md),
[decision register](decision-register-2026-12-03.json) and
[source ledger](sources-2026-12-03.json) when actual hardware becomes available.
