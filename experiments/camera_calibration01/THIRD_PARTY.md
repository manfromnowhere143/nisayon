# Third-party material

The thirteen unchanged JPEG images under `evidence/input` are OpenCV sample data,
retained from the [OpenCV repository](https://github.com/opencv/opencv/tree/0654a42e19215ef25b1d367d822f3c630447e7c7/samples/data).
Copyright belongs to the OpenCV contributors and original rightsholders.
The upstream [Apache-2.0 license](evidence/input/LICENSE.opencv) is retained
unchanged. The manifest records each original URL, Git blob, length and SHA-256.
These are public sample images, not images captured by Nisayon or at Braude.

OpenCV, mrcal, NumPy and SciPy execute through locked external dependencies;
their code is not vendored here. Their documentation and papers are credited in
the research assessment. mrcal's Apache-2.0 package is used only for the declared
headless numerical path; the optional FLTK interface is not qualified.
SyncHeC was inspected as prior art and is not incorporated: its current source
license restricts use to academic/non-commercial research without separate
permission. Neural calibration weights and their licenses are not redistributed.
