# Can one reference offset explain every residual?

14 December 2026. Development analysis planned from public revision
`442e88cffcba5917a2507ba97f33437db2654ae2`. The historical camera
results are exposed. I checked the retained OpenCV 5 packet with
its existing verifier before choosing this test.

## Decision

A placement reference has one uncertain translation over a specified block.
Consider three indicated errors (−5, −2), (5, −2), (0, 6), an inclusive
radial limit of 5, shared radius 6 and no local error. The scalar reader
returns unresolved for each individual radial interval. The first two
radius 5 disks touch only at (0, −2), eight units from the third center.
Every pair fits and the block cannot. These are authored integers.

The [existing scalar check](../../../../src/nisayon/instrumentation/measurement.py)
can apply one limit. The [repeatability check](../../../engineering/MEASUREMENT_REPEATABILITY.md)
uses one shared scalar standard. The [camera experiment](../../../../experiments/camera_calibration01/README.md)
has a single estimate against a reference box. None asks whether
all planar measurements can pass with the same reference translation.

Implement that finite question with signed integer vectors, one shared
disk and a separate bounded disk for each reading. A block passes only
if complete and every allowed realization passes. Reject a block only
with proof that the observed constraints cannot all hold. Leave the
remaining cases unresolved. Test whether removing the shared magnitude
limit could change a rejection. Never treat a fitted offset as measured
calibration. Limit the operation to a single stable reference and frame.

## Exposed comparison fixed before computing the new outcomes

Use the existing three OpenCV 5 configurations, three folds, all 13
assigned images per method and the original best RMS pose per detected
image. This path can recheck both pose hypotheses with the retained
scalar projection and locked base NumPy. Do not refit. Preserve failed
detections. Each image assigns 54 corners. No reserved answer or new
acquisition. A second analysis pools all assigned validation corners
per method and fold to ask whether a single image-plane translation
can fit a whole calibration. Never pool different fits.

Take projected minus detected coordinates. Round each component to
the nearest millionth pixel and allow one millionth pixel radial
error for this quantization. That allowance covers rounding the
computed residuals only. It supplies no detector or numerical accuracy
guarantee. Use an illustrative shared radius of half a pixel and test
both half-pixel and one-pixel radial limits. Record the unconstrained
minimum maximum residual on the rounded observations, irrespective of
threshold. These are image questions, with no claim about physical
motion, independent standards or calibration accuracy.

Compare per-reading bounds, pair feasibility, a separate ordinary
closed-disk intersection algorithm and the exact solver. Count
all outcomes by assignment and check certificates independently
of the solver. Test missingness, incompatible context, altered
evidence, tangency, unequal radii and nearly equal large coordinates.
A disagreement with the geometric comparison or an unverifiable
certificate blocks publication. If joint reasoning decides nothing
extra here, retain the tie. Report measured execution and review
cost separately. Human and acquisition costs are unknown.
