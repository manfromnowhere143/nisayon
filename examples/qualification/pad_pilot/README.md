# Measure a pad change under supervision

I need to tell whether the object moved relative to the gripper before I can
attribute any difference to the pad. A frame fixed to a compressible pad can
move with the quantity of interest. Register the reference to the gripper
body, document the chosen axis and keep the object's feature visible.
This is a blank, offline [Braude intake](../../../docs/engineering/BRAUDE_PILOT.md).
There are no equipment settings, samples or laboratory approvals in this directory.

## Start with the instrument

Run from the repository root with Python 3.12 and the base lock.

```sh
uv run --frozen python -m examples.qualification.pad_pilot.review
```

The supplied [plan](plan.json) and [observations](observations.json) return
`unresolved` and exit 1. Copy both into a new private directory for each
prospective block plan. Keep raw records there. Supply that directory as the
last argument. Exit 0 means complete records within declared measurement
limits. Exit 1 covers invalid or unresolved inputs. Exit 2 reports invocation
or file errors. Every output leaves the physical decision unresolved.

1. Verify the exact robot, gripper, firmware, permitted program, object,
   mounting surfaces, supervision, camera access and reference instrument on
   site. Record material, geometry, thickness, placement, attachment,
   wear, tool pose, start and end events, reset, support, setdown and
   restoration criteria. The controls and review run offline. A model
   designation supplies none of the calibration or acquisition guarantees.
2. Define an axis in the rigid gripper frame and a signed object coordinate
   projected on it. Record the object feature and gripper feature simultaneously
   at both prescribed events. Prefer a directly read displacement standard
   where access allows. For imaging, qualify scale and distortion over the
   entire motion, exposure timing, changing depth and out-of-plane motion.
   A single planar projection is only applicable with a justified depth bound.
   If there is no independent standard, leave the measurement unresolved.
3. On a stationary check standard with unchanged pads, freeze independent
   calibration IDs and an interval for the true displacement. Declare the
   useful difference and gauge error, gauge spread and ordinary unchanged-pad
   spread limits from the engineering decision. Populate `gauge_trial_ids`
   before acquisition. At least two readings are needed for a spread.
   This is an arithmetic minimum. It supplies no power calculation.
4. Record the exact SHA-256 of the calibration files and the evidence supporting
   the bounds. Freeze the completed plan and keep the printed `plan_sha256`
   separately before collecting results. Use it in the observations file.
   The plan digest uses the SDK's sorted, compact JSON encoding. A digest
   alone cannot attest that this order was followed.

## Conservative uncertainty budget

The per-event position in micrometres is object coordinate minus gripper
coordinate, expressed on the same registered axis. The reading is after
minus before. Use signed integer micrometres and include digitization in
the bounds. For each event, enter absolute upper bounds for localization of
both features, frame registration, scale and distortion, deformation and
drift. Bound the effect of timing by rounding **up** the product of the
relative speed bound in µm/s and exposure plus skew in ns, divided by
one billion. Add these terms without assuming cancellation. The displacement
bound is twice the event bound. A contrast of displacements costs twice
that again. Include the standard's own interval in the separate
[repeatability audit](../../../docs/engineering/MEASUREMENT_REPEATABILITY.md).
A common offset can cancel only under a demonstrated shared mapping.
Record the justification in the artifact bound by `basis_sha256`.
If the contrast bound reaches the meaningful change, this intake cannot
resolve the decision. An unbounded contribution cannot be set to zero.

I chose a bounded check because the distributions and covariance are
unknown. [NIST process control](https://www.itl.nist.gov/div898/handbook/mpc/section2/mpc21.htm)
motivates the separate check standard. The [hand-eye comparison by Enebuse
et al.](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0273261)
examines noise and motion range. Neither source supplies limits for this
apparatus. The [camera assessment](../../../docs/engineering/CAMERA_CALIBRATION.md)
retains the alternatives if displacement is not directly accessible.

## Preserve every installation and attempt

Use one ordered `installation_plan` entry per installation. Each entry has
`installation_id`, `condition`, `configuration_sha256` and the ordered
`trial_ids`. Give each installation a new ID. Repeated grasps within one
mount are not independent installations. First record ordinary variability
under `unchanged` pads. Only after measurement and repeatability support the
next comparison, freeze a new plan including unchanged controls. Counterbalance
the permitted `sham` removal and replacement and `changed` material across
installation blocks. Finish with `restored` and measure the restored state.
Keep a sham even if it looks identical in a photograph. Check grip settings,
motion program and pad geometry for confounding. Do not run a controller
cross until a later study has its own design and authorization.

| Field in observations | Record |
| --- | --- |
| `reference` | Independent signed `lower`, `upper` bounds in µm and `raw_sha256` for the standard |
| `gauge[]` | Each reading has `trial_id`, `raw_sha256`, `before_um`, `after_um` and `status` |
| `installations[]` | One attempt per planned trial, with `installation_id`, `configuration_sha256`, `record_sha256`, `wear_and_carryover`, `setdown` and a `reading` in gauge format |
| `record_sha256` | Bind the installation record, mounting observations, support availability, operator actions, timing, actual outcome, reset, wear and restoration evidence |
| `status` | `observed`, `missing`, `unmeasured`, `occluded`, `sensor_invalid`, `out_of_distribution` or `abstained`. Use null coordinates for unavailable observations and retain an attempted-acquisition record |
| `setdown` | `observed` only for the declared supported outcome, otherwise `failed` or `unknown` |

Use one capture digest per reading, including the standard. For a shared
recording, hash a per-reading manifest with the recording digest, stream
and exact time span or frame range. Exclude the trial label from that
identity. Use the declared order for the gauge and the installation
trials. Several trials on a single mount may cite one installation record.
A reinstallation requires a new record even if the nominal configuration
is unchanged. Include material in the configuration digest. A changed
material cannot cite an original, sham or restored configuration.

I tested this with synthetic records. The initial reader counted one
capture twice under different trial names and accepted reversed gauge
order. The [regression tests](../../../tests/engine/test_contact_packet.py)
now exercise both cases, a shared record across mounts and a mislabeled
material. Distinct digests cannot prove distinct events or detect every
overlap between selected frames.

Every adverse or missing attempt stays in the denominator. Preserve raw
artifacts outside this public example. The reader checks supplied identities,
order, intervals and setdown declarations. It cannot authenticate the raw
artifacts, independence, bounds, setdown or operator reports. It estimates
no pad effect. A supervised human change would establish a different kind
of evidence from the [G1 simulations](../contact_transition/README.md).
