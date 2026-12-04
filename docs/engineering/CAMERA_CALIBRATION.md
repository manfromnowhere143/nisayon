# Camera calibration for a consequential measurement

Assessment: 4 December 2026. Literature cutoff: 3 December 2026.

Camera calibration is a useful Nisayon capability when it establishes whether a
measurement can support a particular decision and what a configuration change
invalidates. A new general-purpose calibrator would overlap substantial existing
work. The defensible direction is **task-specific calibration qualification**,
using strong replaceable estimators and independently measured references. This
assesses the capability proposal; no external offer, price or rental terms were
provided for evaluation.

The immediate question is whether a camera can resolve object motion relative to
the gripper well enough to distinguish a pad effect from measurement error and
grasp variation. Intrinsics, distortion, metric scale, reference frames and
exposure timing are separate obligations. A camera calibrated for an attractive
image reconstruction may still be unsuitable for this measurement.

The [first implementation study](../../experiments/camera_calibration01/README.md)
compares nine configurations across three fixed folds. It retains the public
images, a failed detection, every fit, both planar pose initializations, numerical
checks and conditional uncertainty diagnostics. It establishes executable
research infrastructure. It does not calibrate a Braude camera or demonstrate
leadership over the field.

## What the frontier changes

| Area | Evidence inspected through the cutoff | Decision for this mission |
| --- | --- | --- |
| Geometric models | [Schöps et al., CVPR 2020](https://openaccess.thecvf.com/content_CVPR_2020/html/Schops_Why_Having_10000_Parameters_in_Your_Camera_Model_Is_Better_CVPR_2020_paper.html) evaluates dense central/noncentral models; [mrcal](https://mrcal.secretsauce.net/lensmodels.html) provides parametric and spline models | Compare simple and flexible models using coverage and withheld measurements. Our small sample study does not support promoting the spline configuration. Wide-angle/noncentral optics require a new comparison. |
| Learned intrinsics | [GeoCalib](https://github.com/cvg/GeoCalib/tree/1dedb29f94fc11b896c5f572005978aeebccd67f), [AnyCalib](https://github.com/javrtg/AnyCalib/tree/027a8497d893f4b2596f23d6324c05e4b81064ed) and [LiteCalib v1, 26 November 2026](https://arxiv.org/html/2611.36291v1) provide geometric-field or ray-based inference | Serious candidates for initialization, natural-scene cross-checks and changing intrinsics. None supplies measured target scale. GeoCalib fixes the principal point to image center; cropping matters. LiteCalib's reported GPU/Jetson timings are not Apple Silicon measurements. No local neural result is claimed. |
| Model selection | [Automatic Reproducible Camera Intrinsic Calibration, September 2026](https://arxiv.org/html/2609.10082v1) compares model-conditioned filtering and pose-only held-out validation | Keep validation separate from fitting. Our comparison freezes detections and disables rejection to expose model differences; it is not a reproduction of that complete pipeline. A verified runnable release was not located. |
| Measurement uncertainty | [mrcal's uncertainty analysis](https://mrcal.secretsauce.net/uncertainty.html) distinguishes sampling uncertainty from model error | Compute its conditional projection diagnostic; preserve model bias, target error and common reference error separately. A small covariance is not a physical certificate. |
| Acceptance and observability | [VeriCalib, October 2026](https://arxiv.org/html/2610.28791v1) explicitly studies structured uncertainty, detectability and accept/recollect decisions for target-based LiDAR–camera calibration | This is direct prior art, not a capability Nisayon can claim to have invented. Its internal checks cannot expose every common-mode bias. The observed repository contains release documentation, not a runnable implementation. |
| Target geometry | [Beyond Reprojection Error, August 2026](https://arxiv.org/html/2608.05066v1) compares ray metrics and planar/3D targets | The simulated 3D-target advantage did not become a blanket physical advantage: fabricated planar targets performed better in its real study. Select a target by measured fabrication error, workspace coverage and task error. Do not purchase or print a complicated target merely for novelty. |
| Independent comparisons | [Huai et al., 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11510980/) compares six geometric tools on simulated and real wide-angle data; [Enebuse et al., 2022](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0273261) compares six hand-eye methods | Model suitability, initialization, noise and motion range change the ordering. The hand-eye study's physical results use relative consistency errors because absolute ground truth was unavailable. Neither comparison qualifies our hardware. |
| Hand-eye and timing | [SyncHeC, November 2026](https://arxiv.org/html/2611.02999v1) jointly fits pose and latency using rendering, metric depth and continuous kinematics; Kalibr/iKalibr cover appropriate camera–inertial rigs | Keep a joint space/time backend boundary. Actual meshes, depth, timestamps and informative motion are prerequisites. SyncHeC's inspected source has CPU/CUDA paths, but the released planner differs from the paper's full acquisition planner; its noncommercial license prevents assuming unrestricted product use. No local replication. |
| Acquisition | [Calibration Wizard, ICCV 2019](https://openaccess.thecvf.com/content_ICCV_2019/html/Peng_Calibration_Wizard_A_Guidance_System_for_Camera_Calibration_Based_on_ICCV_2019_paper.html) already chooses informative next views | Guided capture is established prior art. The proposed Nisayon question is whether choosing observations for a specific decision preserves valid outcomes at lower complete cost. That advantage remains unproved. |

This is a focused, source-bound assessment, not an exhaustive proof or code audit
of every method. The [source ledger](sources-2026-12-03.json) records inspection
depth, exact revisions, dates and unreplicated claims. TESO's 2026 stereo-drift
record was discovered, but its full text could not be retrieved during this
assessment; it is a pending comparator, not a source for a selected algorithm.
LiDAR–camera methods such as UniCalib solve a different extrinsic problem and
require sensors not established in the Braude record.

## Calibrate what the decision actually uses

For central projection, scaling every target coordinate and camera translation
by the same positive factor leaves image coordinates unchanged. The retained
study verifies this with a factor of 1.02. Independent target dimensions or a
separate metric observation are therefore necessary to distinguish these worlds.
Holding out images of the same incorrectly dimensioned target cannot supply that
missing information.

Some errors can be made irrelevant to a specific measurement. With
`T_camera_object` and `T_camera_gripper` mapping into the same camera frame,

\[
T_{gripper,object}=T_{camera,gripper}^{-1}T_{camera,object}.
\]

An identical rigid left-transform on both poses cancels exactly. The constructed
control verifies that cancellation; a common scale error still changes relative
translation. Separately estimated distortion, occlusion, asynchronous poses and
rolling shutter generally do not produce one identical rigid transform, so the
cancellation does not excuse them. A monocular point without depth or geometric
constraints also does not establish arbitrary three-dimensional slip.

More generally, for a task quantity `g(theta)`, locally unobservable parameter
directions `N` need not prevent a decision if `J_g N = 0` under the declared model.
That is a local sensitivity condition, not a global guarantee or a new theorem.
The research question is whether we can identify and independently check such
conditions before deciding which calibration evidence must be reacquired.
Joint covariance must preserve cross terms; treating two estimates with a shared
reference as independent can misstate relative error.

Timing belongs in the same measurement budget. As a constructed sensitivity
example, 5 ms at 0.2 m/s corresponds to 1 mm of motion. This is not a measured
Braude error. Exposure intervals, row timing and robot/image synchronization must
be measured before assigning an analogous bound to a real trial.

## Implementation and replacement boundaries

```mermaid
flowchart LR
    accTitle: Camera evidence and physical measurement qualification
    accDescr: Captured images and settings enter replaceable estimation backends. Image validation checks numerical fit. Independent dimensional and timing references are separately required for a physical decision. Configuration changes trigger applicability review in the existing engine. Current implementation is an offline research comparison; physical qualification remains open.
    I["Images + acquisition assignment<br/>sensor · optics · pixel mapping · clock"] --> E["Replaceable estimator<br/>geometric / learned proposal"]
    E --> V["Withheld image checks<br/>residuals · hypotheses · invalidity"]
    R["Independent references<br/>dimensions · workspace · timing"] --> M["Task measurement check<br/>supported / rejected / unresolved"]
    V --> M
    C["Configuration change"] --> Q["Existing dependency engine<br/>retain applicable evidence · rerun affected checks"]
    M --> Q
    Q --> F["Fresh physical confirmation<br/>still required"]
```

`experiments/camera_calibration01` is isolated research code. It does not add a
second qualification engine, a live robot controller or a production camera
service. The existing [physical interface](PHYSICAL_INTERFACES.md), bounded
measurements and `CheckContext` remain the integration route. A production
backend must emit raw-image/configuration identities, camera model, frame and
unit conventions, observation interval, hypotheses, uncertainty assumptions and
processing cost. It must not convert an optimizer's success into acceptance.

The tested coordinate transport handles explicit axis scaling and translation,
including pixel-center offsets. An image resize is eligible for that mathematical
transport only when the optics and mapping really are unchanged; new sampling
and detection errors still need validation. Refocus, zoom, stabilization, lens or
mount changes, undocumented crops and clock resets are different interventions.
The existing dependency declaration must identify their affected checks.

## The physical gate

Before selecting a camera/target or claiming a calibrated displacement, obtain
the actual sensor/lens identity, mounting geometry, focus/aperture, resolution,
crop, exposure/rolling-shutter behavior and synchronization capability. Define
the displacement, workspace and acceptable decision error in physical units.
Measure target spacing and flatness with a suitable independent reference and
record its uncertainty. These are measurement inputs, not assumptions to fill in.

Capture varied orientations, ranges and field positions under the intended
settings. Separate development/model selection from fresh confirmation; reserve
independently measured workspace checks that do not merely reuse the fitting
target's dimensions. Compare competent geometric calibration, appropriate
learned initialization and the simplest adequate task measurement. Count failed
captures, setup, resets, inference, verification and operator effort.

Then apply one declared change, such as a documented pixel crop or a real focus
change, and compare full requalification against the proposed selective
procedure. Accept an efficiency claim only if both reach the same justified
physical decision with all costs counted. Additional cameras, LiDAR, neural
training and automatic robot motion are not prerequisites for starting this
bounded investigation. The outstanding Ricci controller regression remains open.
