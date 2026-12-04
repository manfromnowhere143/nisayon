# CameraCalibration01 · image fit and metric validity

The most flexible model produced the lowest training residual and the worst
held-out residual in this small comparison. Equivalent OpenCV and mrcal rational
models agreed numerically. Every successful model remained unable to resolve
target scale from images alone.

This is an exposed development study on **13 public OpenCV images**, with **12
successful detections**, nine configurations and three fixed folds: **27 fits**
and **216 checked validation pose hypotheses**. The failed `left11.jpg` detection
remains in every configuration's assignment. `left10.jpg` is absent upstream.
The [contract](CONTRACT.md), [raw evidence](evidence), [summary](evidence/summary.json)
and [research assessment](../../docs/engineering/CAMERA_CALIBRATION.md) are retained.
There is no independently measured target dimension, camera identity or physical
ground truth in this packet. **All metric qualification results are unresolved.**

## Results

RMS is Euclidean two-coordinate pixel error per corner. Training RMS pools the
three training sets; validation RMS pools each detected image once after fitting
only its board pose with fixed intrinsics. Each image has 54 corners. Folds are
the sorted input index modulo three, assigned before fitting.

| Implementation / model | Training RMS, px | Held-out RMS, px | Median fit, ms |
| --- | ---: | ---: | ---: |
| OpenCV 4.14 / Brown 4 | 0.255743 | 0.286794 | 5.00 |
| OpenCV 4.14 / Brown 5 | 0.255414 | 0.287590 | 5.38 |
| OpenCV 4.14 / rational 8 | 0.253309 | 0.286067 | 12.76 |
| mrcal / OPENCV8 | 0.253309 | 0.286067 | 21.99 |
| mrcal / OPENCV12, including thin prism | 0.252685 | 0.288530 | 37.48 |
| mrcal / bounded stereographic spline | 0.238423 | 0.332150 | 43.21 |
| OpenCV 5.0 / Brown 4 | 0.255743 | 0.286794 | 7.57 |
| OpenCV 5.0 / Brown 5 | 0.255414 | 0.287590 | 6.75 |
| OpenCV 5.0 / rational 8 | 0.253309 | 0.286067 | 17.49 |

The rational model's tiny validation improvement over Brown 4 does not establish
a population advantage. The spline result concerns this 8-by-6 control grid,
initialization and limited image coverage, not spline calibration in general.
No model is promoted to Braude deployment. Brown 4 remains a useful baseline;
mrcal remains a complementary uncertainty/model-comparison backend.

Native mrcal RMS uses a different normalization; the table recomputes one common
metric. Automatic outlier rejection is disabled and observations are shared, so
this is not a benchmark of each tool's best acquisition/filtering pipeline.
mrcal starts from the same training subset's OpenCV Brown 4 estimate, with board
warp disabled. Only the spline uses regularization. Both IPPE planar initial
hypotheses are refined and retained; lower residual does not prove physical pose.

Conditional mrcal uncertainty was computed for all nine fits on a 5-by-5 pixel
grid at ranges of 10, 30 and 100 **unqualified target squares**. Some field-edge
values are much larger than the fit residual. They assume the model and sampling
noise description are appropriate; target scale, shared bias and physical
coverage have not been independently verified. No metre-valued uncertainty is
derived from these outputs.

## Verification and limits

The separate verifier checks every assignment and input/source digest and
recomputes recorded pose residuals without rerunning optimization. Brown/rational/
thin-prism projection uses a separately written scalar implementation; spline
verification still uses mrcal's projector and is explicitly weaker. All 27 fits
pass the declared numerical checks. The scale control multiplies camera-space
target points by 1.02 and preserves projection within 1e-8 px. It illustrates
central-camera scale ambiguity; it does not allege an error in the public target.

The 34 software controls include exact bounded-reference decisions, missing
references, poles/nonfinite values, pixel-center transforms, shared rigid-frame
cancellation, retained comparison audits and omitted/duplicated assignments.
The reference-box arithmetic is exact for the supplied finite binary values;
the physical validity and coverage of that box are external premises. A later
independent physical confirmation campaign is still required.

The local host was Apple M1 Pro, 16 GiB, macOS 14.4, Python 3.12.13. Timings are
medians of three fits, one per fold, with requested numerical thread limits.
mrcal fit cost includes its OpenCV initialization. Per-trial complete fitting,
validation and uncertainty times and acquisition/decoding times are separately
retained. Import/environment setup, physical acquisition, thermal endurance and
repeatability of the timing distribution are not covered. These numbers are not
a real-time guarantee or a rigorous speed ranking.

OpenCV 5.1's available arm64 wheel requires macOS 15. The compatible 4.14 and 5.0
wheels were executed; no 5.1 source build is claimed. mrcal 2.5.3 source was
examined for changes, but the available tested wheel is 2.5.2.post1. The adapter
sets distortion optimization explicitly, avoiding dependence on a default fixed
in 2.5.3. This is not complete equivalence to 2.5.3. Its optional FLTK dependency
failed to build initially and is explicitly excluded in the isolated headless
lock. GUI behavior is untested. Preflight adapter failures and their corrections
are retained in `evidence`; none is presented as a successful experiment.

## Reproduce

From the repository root on the declared Apple Silicon environment:

```sh
uv sync --frozen --project experiments/camera_calibration01
uv sync --frozen --project experiments/camera_calibration01/opencv5
export PYTHONPATH="$PWD:$PWD/src"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
experiments/camera_calibration01/.venv/bin/python -m pytest experiments/camera_calibration01/test_geometry.py experiments/camera_calibration01/test_evidence.py
experiments/camera_calibration01/.venv/bin/python -m experiments.camera_calibration01.verify --input experiments/camera_calibration01/evidence/input --detection experiments/camera_calibration01/evidence/detection-01 --run experiments/camera_calibration01/evidence/comparison-01 --out artifacts/camera-audit-new.json
experiments/camera_calibration01/.venv/bin/python -m experiments.camera_calibration01.run --detection experiments/camera_calibration01/evidence/detection-01/corners.json --profile opencv4_mrcal --out artifacts/camera-comparison-new
experiments/camera_calibration01/opencv5/.venv/bin/python -m experiments.camera_calibration01.run --detection experiments/camera_calibration01/evidence/detection-01/corners.json --profile opencv5 --out artifacts/camera-opencv5-new
```

Create `artifacts` if absent. Each output destination must be new. To redetect,
run `python -m experiments.camera_calibration01.detect` under the first environment
with `evidence/input` as its positional input and a new `--out` directory. The
historical detector source is retained separately from later formatting. Input
hashes provide integrity, not authentication or physical truth. See
[third-party attribution](THIRD_PARTY.md).
