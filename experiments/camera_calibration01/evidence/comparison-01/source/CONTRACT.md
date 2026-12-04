# Camera calibration: image fit, measurement validity and change

Frozen development design, 4 December 2026; literature cutoff 3 December.
This is an exposed local implementation study, not a camera certificate,
independent confirmation campaign or comparison of all calibration methods.

Use all thirteen `leftNN.jpg` images in the pinned OpenCV 4.14 sample directory.
Retain their exact bytes and acquisition hashes. The absent left10 is not a
failed acquisition. Detect the declared 9-by-6 inner-corner grid once with the
4.14 sector-based detector. Retain failed detections and every coordinate.
No method may choose its own easier detection subset.

Before fitting, assign images by sorted index modulo three to three development
validation folds. For each fold, calibrate on the remaining images and estimate
only the board pose on each held-out image. Report every image's pixel residual,
training residual, invalidity and wall time. No method is selected or promoted
by training residual alone. Pose-only validation is not an independent check of
target dimensions, robot/world frame, image timestamps or metric accuracy.

Compare OpenCV 4.14 and compatible 5.0 with Brown four-distortion, Brown
five-distortion and rational eight-distortion models. Compare mrcal 2.5.2.post1
with OPENCV8, OPENCV12 and a bounded splined-stereographic model if initialization
and support checks succeed. Keep unavailable/invalid configurations in the
report. Disable automatic data rejection for the shared-observation comparison.
Record regularization and initialization explicitly. Use the same observations,
board convention and CPU thread limits. OpenCV 5.1's available arm64 wheel needs
macOS 15; the observed host is 14.4. No source-build or newer-OS result is claimed.

Use a separately written scalar projection check for OpenCV-compatible models.
Compare fitted projections against that check. For all successful fits, scale
both target coordinates and board translations by 1.02 and verify projection
invariance. This is a constructed scale ambiguity, not evidence that the public
target was misprinted. Preserve an independent metric-reference requirement;
none is supplied by the sample images.

Separately test known pinhole/Brown geometry, positive depth, invalid values,
coordinate changes, shared-reference error and missing observations. Intrinsics
may be transported only through a declared tested pixel-coordinate mapping.
An optics/focus change is not an image-coordinate transform. Do not claim a
physical uncertainty bound from an optimizer covariance or a model confidence.

The fitting libraries are research backends. Existing Nisayon evidence and
measurement interfaces retain configuration, raw bytes, references and decisions.
No second engine, live camera access, robot motion, model training, purchase or
customer communication is part of this study. Preserve the Ricci regression gate.

Preflight corrections before the complete comparison: the scalar checker now
supports all twelve distortion terms (including thin prism) in mrcal OPENCV12.
Its suffix counts distortion terms, not the four core intrinsics. The uncertainty
adapter supplies an explicit absent point-observation index array, required by
mrcal's analysis path even though the board optimizer accepts its omission.
These adapter errors and the initial GUI-dependent install failure are retained.
Common RMS below means Euclidean two-coordinate pixel error per corner; backend
native RMS conventions are recorded separately. Comparison tolerances are 1e-8
pixels for scalar/native projection, 1e-8 pixels for scale invariance and 1e-6
pixels for recomputed recorded residuals. They are numerical checks, not camera
accuracy specifications. No physical tolerance is inferred from them.
