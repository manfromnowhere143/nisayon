# Review from a clean environment

Use the [source and installed commands](../../../../examples/qualification/planar_reference/README.md)
with Python 3.12 or 3.13 and uv. The wheel is a local build of
`nisayon-workspace` 0.3.0rc2. The hosted v0.2.0 release has a different scope.
Keep the original input and separate contract and capture digests.

The [illustrated input](left12.json) and [certificate](proof.json)
can be reviewed with the installed package without NumPy, a simulator,
the original camera tools or the source checkout. The result concerns
these retained residuals under the supplied error model.
