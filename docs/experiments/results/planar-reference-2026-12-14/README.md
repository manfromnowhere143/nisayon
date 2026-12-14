# Can one offset explain every corner?

I checked 54 corner residuals from one retained camera image. At a
tolerance of 0.54 pixels, **every pair allows a translation**. Corners
44, 13 and 20 together rule out every translation, even if I remove
the limit on how far the reference can move.

![Three allowed translation disks overlap in pairs. The enlarged gap at the best offset is outside all three disks.](translation.svg)

This is an image-plane calculation on a stored Brown 5 fit for
`left12.jpg`. I chose this illustration **after** the two planned tests
tied a simpler pairwise check. The [plan](DESIGN.md) preceded the new
calculations. The [inputs](left12.json) and [proof](proof.json) are
sufficient for [offline review](../../../../examples/qualification/planar_reference/README.md).
The original camera poses were fitted using these corners. There is no
independent measurement of placement error in this study.

## The two planned tests

[CameraCalibration01](../../../../experiments/camera_calibration01/README.md)
retained the original images, corner detections, model parameters and
two pose hypotheses per successful validation. I used all three OpenCV 5
models, each fitted in three folds. The existing verifier checked the
input digests and 72 validation pose hypotheses before I used the
original minimum RMS pose. I kept the pose fixed. Each detected image
supplies 54 projected minus detected pixel coordinates per model.

A single translation can move every residual by the same vector, with
length at most half a pixel. I rounded each computed coordinate to a
millionth pixel, then allowed one millionth pixel of local radial error
to cover that rounding. This does **not** cover detector error,
projection accuracy or real camera uncertainty. The two thresholds
are illustrative engineering questions.

Counts below are **within bounds / violated / unresolved**. Each image
row has 39 assignments, three models on 13 images. Each fold row
pools all validation corners for one fit across its assigned images,
giving nine assignments. Both analyses use the same exposures.

| Block and limit | Separate bounds | Every pair | Ordinary disk intersection | Nisayon |
| --- | ---: | ---: | ---: | ---: |
| Image, 0.5 px | 0 / 12 / 27 | 0 / 27 / 12 | 0 / 27 / 12 | 0 / 27 / 12 |
| Image, 1 px | 9 / 0 / 30 | 9 / 0 / 30 | 9 / 0 / 30 | 9 / 0 / 30 |
| Fold, 0.5 px | 0 / 6 / 3 | 0 / 9 / 0 | 0 / 9 / 0 | 0 / 9 / 0 |
| Fold, 1 px | 0 / 0 / 9 | 0 / 0 / 9 | 0 / 0 / 9 | 0 / 0 / 9 |

The half-pixel image check ruled out 15 more assignments when I
preserved the common offset. All 27 violations survived removing the
translation bound. Moving the image origin farther cannot repair them.
Three assignments per limit retain the failed `left11.jpg` detection.
Missing readings prevent support. A contradiction among available
readings still rules out the whole block. No method received a new
image, a new robot run or a privileged label.

The [conventional implementation](../../../../examples/qualification/planar_reference/conventional.py)
tests disk centers and pairwise circle intersections against **every**
disk. It compares terms with square roots by integer sign tests. This
differs from checking only that each pair meets. It agreed with Nisayon
on all 96 decisions and on unrestricted feasibility where readings
exist. That is a logical cross-check by the same author. There is no
misclassification rate against external physical truth.

## When the pairwise shortcut stops working

The [follow-up](sensitivity.json) computes the first feasible integer
tolerance for pairs and for all readings. The interval between those
values is exactly where the shortcut misses an impossibility.
Seventeen of 36 image and model blocks with detections and four of
nine pooled folds have a nonempty interval. Three image assignments
have no readings. These counts are descriptive, with no independent
sampling or statistical inference.

For the illustrated Brown 5 block the signed residuals of corners 44,
13 and 20 in pixels are (−0.640277, −0.224853), (0.384804, −0.171105)
and (−0.026121, 0.558392). The index starts at zero.

| Inclusive radial tolerance on the millionth-pixel grid | Conclusion |
| --- | --- |
| Below 0.513244 px | A pair already rules out a common explanation |
| 0.513244 through 0.555558 px | All pairs fit separately. No single translation fits the block |
| 0.555559 through 1.178612 px | Some allowed translations and local errors pass. Others fail |
| At least 1.178613 px | Every allowed realization passes |

These numbers describe the computed residuals only. At the illustrated
0.54 px tolerance, increasing the local error allowance to 0.015559 px
still rules out a fit. At 0.015560 px the result becomes unresolved.
The [regression test](../../../../tests/instrumentation/test_planar.py)
checks both values. An unmeasured error of this scale could change the
answer. Independent measurement remains essential.

For equal local radii, the first joint fit follows from the smallest
enclosing circle when its center is inside the declared translation
bound. The [calculation](../../../../examples/qualification/planar_reference/sensitivity.py)
checks that premise for every nonempty block. It subtracts the rounding
allowance after rounding the required radius upward to integer units.
For pairs, use the larger of half the diameter and the largest distance
from the origin less the shared bound. The ordinary intersection
algorithm checks the boundary and its predecessor directly. The
interval calculation concerns observed readings. Missing trials
still prevent a guarantee.

## How to check a decision

Write the actual error as `v_i − b + e_i`. The vector `b` is common
to the block, with norm at most `B`. Each local error has norm at
most `u_i`. The declared model permits every combination of these
vectors. The task requires every norm to be at most `T`.

* Support requires a complete block and `norm(v_i) + B + u_i ≤ T`
  for every reading. Equality passes.
* For any simultaneous pass, the same `b` must lie inside the disk
  centered at each `v_i` with radius `T + u_i`, and inside the radius
  `B` disk at zero. This is also sufficient for the observed rows
  because each local error may point toward its own residual's origin.
* If these closed disks have empty intersection the requirement is
  violated, even if no particular reading is known to fail. All other
  cases stay unresolved. Invalid declarations are reported separately.

For a disk of center `c_i` and radius `r_i`, define its power at `z`
as `p_i(z) = ‖z − c_i‖² − r_i²`. The intersection exists exactly when
the minimum of the largest power is nonpositive. This value is in
squared units. It is **not** a distance to move the robot.

For nonnegative weights summing to one, take their weighted center
`m = Σ w_i c_i`. At any point `z`, the largest power is at least

```text
Σ w_i p_i(z) = ‖z − m‖² + Σ w_i (‖c_i‖² − r_i²) − ‖m‖².
```

The last two terms give a lower bound. If **every** power at `m`
is at most that bound, the minimum is proved. A reviewer checks
rational weights, this identity and a single scan of the original
disks. The search need never run during review.

At the minimum, zero lies in the convex hull of the active gradients.
Otherwise a separating direction strictly decreases every active
power, and the finite inactive set has slack. In the plane three
active centers suffice by Carathéodory's theorem. The solver adds one
strictly violating disk to the previous support and checks subsets of
at most three from those four. The minimum strictly increases because
the old weighted bound is attained at a unique point. Only finitely many
supports exist. This is a termination argument, with no real-time promise.

## Alternatives and prior work

[Welzl's smallest enclosing disk](https://www.ibr.cs.tu-bs.de/courses/ws2122/ag/otherstuff/smallest-disk-welzl.pdf?lang=en)
and [weighted power balls, Proposition 10](https://drops.dagstuhl.de/storage/00lipics/lipics-vol308-esa2024/LIPIcs.ESA.2024.29/LIPIcs.ESA.2024.29.pdf)
provide precedents for small supports and weighted centers. The
[CGAL package](https://doc.cgal.org/latest/Bounding_volumes/classCGAL_1_1Min__sphere__of__spheres__d.html)
addresses enclosure, a different objective from intersecting disks
of unequal radii. The derivation here specifies the exact comparison.
I did not run the authors' software.

[CLOSURE](https://arxiv.org/html/2403.09990v1) treats much richer 6D pose
uncertainty sets through boundary sampling and enclosing balls.
[Conformal keypoint propagation](https://arxiv.org/pdf/2303.12246)
uses statistical calibration and exchangeability assumptions.
[JCGM 106 §8.3](https://www.bipm.org/documents/20126/2071204/JCGM_106_2012_E.pdf)
discusses guard bands and decision risks. This finite calculation
assumes hard bounds supplied by the caller. It assigns no probabilities.
A shared additive bias must be justified within one stable frame.
Rotation, distortion, scale, changing mounts, unobserved motion and
time-dependent drift need their own treatment.

## Work and limits

The [first comparison](results.json) and [timings](costs.json) cover
96 block decisions on CPython 3.12.13 and NumPy 1.26.4. Verification
and input preparation took 0.115 s. The separate geometry script took
0.296 s, including its simpler controls. The engine took 0.281 s for
validation, solution and certificate generation. Additional proof
review took 0.235 s. The complete measured loop took 1.156 s including
input preparation and writing the 96 cases and reports, before writing
the aggregate summaries. These times overlap with the total. The
geometry script starts from parsed records. Its output has no portable
proof. One run with unequal deliverables cannot establish a speed or
cost advantage. Historical image acquisition, development, human
review and complete owner cost are unmeasured.

[Run or challenge the study](../../../../examples/qualification/planar_reference/README.md).
A future physical comparison needs independent positions and reference
uncertainty, evidence that the offset remains shared, actual loaded
calibrations and fresh task outcomes after any changed motion.
No physical task was repeated or qualified here.
