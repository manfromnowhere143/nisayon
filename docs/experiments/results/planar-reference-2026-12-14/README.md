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

## A short check without Nisayon

The 0.54 pixel illustration admits a simpler proof. Work in millionths
of a pixel. A possible translation must be within `R = 540001` of every
reported point, including the rounding allowance. For three points
write `S` for the sum of their three squared pairwise distances and
`g` for their centroid. At any proposed translation `b`,

```text
sum_i ‖v_i − b‖² = S / 3 + 3 ‖b − g‖².
```

If all three distances were at most `R`, then `S ≤ 9 R²`. For these
three points **2,745,365,455,060 > 2,624,409,720,009**. That already
rules out a common offset. Equal weights suffice to prove this
violation. The general solver gives the tighter optimum as well.

For each of the 1,431 pairs I also checked a specific offset inside
the half-pixel bound. The midpoint works for all but one pair. For
that pair, half the midpoint works. In general, checking all pairs
of disks separately need not show that two reading disks and the
reference disk have a common point. This extra construction settles
that distinction for the illustration.

Run from the repository root with ordinary Python and assertions
enabled. The calculation uses the pinned coordinates and integers only.

```sh
python3 - <<'PY'
import hashlib, itertools, json
from pathlib import Path

raw = Path("docs/experiments/results/planar-reference-2026-12-14/left12.json").read_bytes()
assert hashlib.sha256(raw).hexdigest() == "0aa892948456674ea15bf7108b7ba3118e21d0b553e4c55b609cb60a530f9676"
packet = json.loads(raw)
plan = packet["contract"]
assert (plan["tolerance"], plan["shared_radius"]) == (540000, 500000)
assert {p["local_radius"] for p in plan["planned_trials"]} == {1}
v = {p["trial_id"]: p["xy"] for p in packet["capture"]["attempts"]}
assert len(v) == 54
R = 540001
for (x, y), (u, w) in itertools.combinations(v.values(), 2):
    a, b = x + u, y + w
    d = 2 if a*a + b*b <= 1000000**2 else 4
    assert a*a + b*b <= (d * 500000)**2
    assert (d*x - a)**2 + (d*y - b)**2 <= (d * R)**2
    assert (d*u - a)**2 + (d*w - b)**2 <= (d * R)**2

three = [v[f"left12_{i}"] for i in (44, 13, 20)]
s = sum((x-u)**2 + (y-w)**2 for (x, y), (u, w) in itertools.combinations(three, 2))
print(s, ">", 9 * R**2)
assert s > 9 * R**2
PY
```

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

## Would one unreliable reading explain it?

I [fixed a follow-up question](CONTAMINATION.md) after seeing the main
results. At 0.5 pixels I let one reported residual in each violated
image be arbitrary. In each violated fold I let one entire observed
image be arbitrary instead. The fitted models and poses stayed fixed.
I retained all original decisions and missing readings.

| Unit allowed to be arbitrary | Original violations | Still impossible for every choice | Remaining readings can fit for some choice |
| --- | ---: | ---: | ---: |
| One corner per image | 27 | 21 | 6 |
| One observed image per fold | 9 | 9 | 0 |

The six exceptions reduce to **two locations**. For each of the three
models the only candidate in `left12.jpg` is corner 44. In
`left14.jpg` it is corner 36. The three models share the detections.
Counting this as six independent indications of detector error would
be a mistake. I would inspect those two locations first.

The illustrated 0.54 pixel case is more fragile. Removing **any one**
of 44, 13 or 20 permits a fit to the remaining 53 readings. No other
single removal does. The other corners alone cannot identify a bad
reading. In every such case the omitted value is unknown, so the full
block remains unqualified.

The proof gives a short way to check every possible omission. A
positive weighted lower bound still holds if all its supporting
readings remain. Only groups touching that support need a new solve.
I checked [all 1,458 corner and 36 image omissions](contamination.json)
by conventional disk intersection. Rechecking just the 66 corner
and 22 image omissions touching a support identified the same
possibilities. These are counts of geometry checks on stored records.
A conventional implementation could also use small supports.
[Geometric optimization with violated constraints](https://link.springer.com/content/pdf/10.1007/BF02570713.pdf)
is established work. This check allows at most one arbitrary group,
with no search for an actual faulty sensor.

A corrupt raw corner could affect the pose fit and move **all** the
projected points. These calculations pertain to supplied residuals.
Testing a detector correction would require recomputing the affected
fits and projections. No exposure was relabeled or discarded.

## What a standard circle routine can settle

I made one further check after the comparison. For the 45 nonempty
blocks with uniform local radii, I used OpenCV 5.0.0 to propose a
center. I supplied each set of coordinates twice as binary32 numbers,
once in pixels and once in millionths of a pixel. Every returned center
was inside the shared bound. I compared the first feasible tolerance
on the original integer grid, including the one-unit rounding allowance.

| Method | Lower than exact | Equal | Higher than exact |
| --- | ---: | ---: | ---: |
| Returned radius in pixels | 0 | 0 | 45 |
| Returned radius in millionths | 2 | 43 | 0 |
| Recheck the pixel center against the original readings | 0 | 45 | 0 |
| Recheck the scaled center against the original readings | 0 | 45 | 0 |

**Neither planned decision limit changed.** The pixel radii raised the
cutoff by 99 or 100 millionths of a pixel. The [OpenCV implementation](https://github.com/opencv/opencv/blob/40738fb16ceddb5fb3fea747585f7ce6abb0605b/modules/geometry/src/shapedescr.cpp#L47-L231)
uses floats and adds a fixed `1e-4f` in input units when constructing
radii. At the other scale, 30 returned circles fell short of enclosing
at least one exact coordinate at their returned center. Two cutoffs
moved down by one grid unit. These were Brown 4 fold 0 and Rational 8
on `left13.jpg` in fold 2. The [individual records](opencv.json) include
all 48 assignments, with three empty blocks.

For this restricted problem I would try the ordinary center first.
Recomputing its maximum squared distance to the integer coordinates
with exact arithmetic recovered every observed cutoff at both scales.
A center inside the reference bound that fits all readings establishes
a possible fit. Failure at that center alone cannot exclude every
other center. The lower bound in the proof resolves that question.
Unequal local radii and a binding reference constraint also change
the optimization. This numerical comparison uses exposed inputs on
one platform. It measures no camera's physical resolution.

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
