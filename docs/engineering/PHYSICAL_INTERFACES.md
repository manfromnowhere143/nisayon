# Physical measurement interfaces

The implemented offline routines accept captured observations and return bounded
checks. Hardware access, perception and experimental decisions remain separate.
No interface establishes that its producer measured physical truth.

| Boundary | Required information | Current implementation |
| --- | --- | --- |
| Captured numeric UR data | Immutable original space-delimited CSV; controller timestamp; required field list; expected period and tolerance | `audit_rtde_csv`; module CLI; original SHA-256; bounded refusal diagnostics |
| Applied drive under one affine clock | Source-bound effort readings, calibrated markers, common binary slot model, applicable labels, explicit erasures and inversion allowance | [Offline drive review](../../examples/qualification/g1_observation/README.md) enumerates joint alignments and distinguishes ideal slot observations from readings available on the original clock. Hardware qualification is open. |
| Clock calibration | Two distinct clock/session IDs; 2–64 shared-event markers; marker evidence identities; justified oscillator-rate bound | `Marker`, `fit_clock`, `ClockFit.map_interval` |
| Scalar physical observation | Measurand, unit, coordinate frame, lower/upper bounds, method, raw and calibration identities, validity state | `BoundedObservation`, `compare_upper_bound` |
| Planar measurements with one shared offset | Frozen signed residuals, one calibrated frame, common translation bound, local radii and inclusive tolerance | [Planar audit and proof review](../../examples/qualification/planar_reference/README.md) check finite feasibility and universal conformity. The retained case concerns pixels. |
| Planned measurement repetitions | Frozen trial IDs and configuration; bounded readings; stable reference; separately chosen error/spread limits | `audit_repeatability`; [contract and arithmetic](MEASUREMENT_REPEATABILITY.md); incomplete attempts remain unresolved |
| Qualified check execution | Named source/code/runtime/data/calibration/protocol dependencies; captured input bytes; mandatory fresh confirmation | Existing `CheckContext`, dependency model and portable check archive; integration example |
| Camera / pose backend | See the proposed physical contract below | [Offline calibration research comparison](../../experiments/camera_calibration01/README.md) implemented; no qualified physical object-pose backend |
| Tactile / force backend | Raw taxel/wrench units, layout/frame, acquisition intervals, calibration, saturation/contact validity and model identity | Interface contract only; hardware/model unavailable in the reviewed mission record |

The CSV timestamp bounds enclose the exact decimal text after conversion from
seconds to nanoseconds. They do not bound the original binary64 timestamp's
quantization, oscillator error or physical acquisition delay. Those errors belong
in the measurement budget. A requirement finer than the recorded representation
needs raw wire timestamps and a justified quantization model.

## Exact bounded clock model

For source time `s`, target time is
`t = target_origin + b + a * (s - source_origin)`.
The declared bound is `1-d <= a <= 1+d`, where
`d = max_drift_ppb / 10^9`. Each physically justified shared-event marker gives
`lower_i <= target_origin + b + a*(s_i-source_origin) <= upper_i`.
The feasible set is the intersection of those closed half-planes and the rate
bound. Convex polygon clipping retains that set using rational arithmetic.
For a source interval, evaluate both endpoints at every feasible vertex and round
the extrema outward to integer nanoseconds. This works because the expression
is affine and the rate is positive. Degenerate segments/points are supported.

Premises: the same event was observed in both domains, its target bounds include
all timing errors, the clock IDs distinguish resets, and a constant affine
relationship with the supplied rate bound holds throughout the calibrated span.
Two distinct marker times are required. No marker is silently removed as an
outlier. Inconsistency refuses the fit. Queries outside the marker span refuse.
Exposure duration, rolling-shutter row time, USB buffering and network delay must
be included or separately bounded; they are not learned from receive times.

The previous software harness's unit-rate mapping is unchanged. Its old evidence
does not silently inherit the new physical model. A future segmented/drift model
needs a new identity and comparison with this baseline and an independent clock
reference. Hardware-trigger/PTP uncertainty must be measured on the actual rig.

## Proposed camera and pose contract

The [camera assessment](CAMERA_CALIBRATION.md) and retained development comparison
now implement target-image fitting, withheld pose checks, independent scalar
projection and finite reference-box arithmetic. Their target-square coordinates
are deliberately unqualified. They do not yet satisfy this metre-valued physical
contract, identify a Braude camera or supply an independently measured reference.

Every future backend must retain the original image/frame identity, sensor and
camera-setting identity, acquisition interval/clock, intrinsics/distortion and
extrinsics calibration IDs, object model/scale identity, implementation/checkpoint
identity and processing duration. A pose is explicitly `T_camera_object`, mapping
object-frame column vectors into the camera frame, with translation in metres and
right-handed rotation. A transform in another convention needs a declared tested
conversion. Do not reuse a camera/world pose as gripper-relative displacement.

Preserve multiple symmetry or planar-pose hypotheses. Covariance must name its
tangent convention and units; a confidence scalar cannot be relabelled covariance.
Validation includes finite values, SO(3) residuals, positive depth, distortion-aware
reprojection on withheld correspondences and independently measured scale. Those
checks can reject implausible poses but cannot by themselves certify metric truth.
Raw and smoothed estimates are retained separately; smoothing may conceal slip
onset. Missing/occluded/OOD/saturated data remain explicitly unavailable.

Learned matching/segmentation/pose can propose hypotheses. Geometric checks and a
calibrated reference evaluate them. Qualify on the actual object, pad, lighting,
occlusion and motion distributions, reporting errors and invalidity together.
FoundationPose's CUDA implementation is a possible separately executed backend;
it is not assumed to run on Metal. A camera target or marker must not alter the
contact surface unnoticed. Device availability and license terms are selection
inputs, not reasons to claim an inferior measurement is equivalent.

## Use with existing evidence

The offline adapter consumes original bytes once. The CLI refuses output overwrite.
For repeatable experiment evidence, pass those bytes as a declared `data` input to
`CheckContext`. The [executable integration example](../../examples/qualification/instrumentation_checks.py)
binds captures, timing, scoring, runtime, population and source files. Its
confirmation is a fresh software invocation on a second declared capture;
different bytes do not prove independent physical trials. The tests exercise
changed inputs, mandatory confirmation and portable archive review after removing
the original evidence directory.

Physical measurement additionally needs calibration and configuration dependencies.
A changed pad or optics calibration invalidates its physical
measurement dependencies even if the parser source is unchanged. Use the existing
portable archive and external assignment pins. A parsed numeric capture is neither
a complete episode nor a valid independent task outcome.
