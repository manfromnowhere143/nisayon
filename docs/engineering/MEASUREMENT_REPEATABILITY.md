# Check repeatability against an independent reference

A sensor can repeat the same wrong answer. The offline repeatability audit checks
both the spread of planned readings and their error relative to a supplied stable
reference. It retains missing and invalid attempts. Its output is a conditional
statement about these readings, never acceptance of the robot or pad change.

The [NIST measurement-control guidance](https://www.itl.nist.gov/div898/handbook/mpc/section2/mpc21.htm)
distinguishes measurement comparability from a properly specified and calibrated
measurement process. The [GUM introduction](https://www.bipm.org/documents/20126/2071204/JCGM_GUM-1.pdf)
requires relevant measurement effects and correlations to enter the uncertainty
model. The [2026 nonlinearity amendment](https://doi.org/10.59161/PPDI3267) further
warns that nonlinear propagation may require Monte Carlo or higher-order terms.
These sources do not supply a Braude uncertainty budget.

## Method and alternatives

For a finite pilot with justified bounds, exact interval extrema answer whether
every admissible reading meets a declared limit. Gaussian propagation would need
a defensible covariance model; Monte Carlo would need joint input distributions
and a convergence check. Conformal or sequential intervals would additionally
need an appropriate calibration/sampling contract. None of those inputs can be
recovered from model confidence, file hashes or repeated identical readings.
Those methods remain alternatives for later population or nonlinear measurement
claims. This implementation does not estimate standard deviation or coverage.

Let the corrected indicated readings be `x_i in [l_i,u_i]`, and one stable
reference be `r in [L,U]`. The possible spread `max(x_i)-min(x_i)` has minimum
`max(0,max(l_i)-min(u_i))` and maximum `max_{i != j}(u_i-l_j)` for at least two
readings. The maximum requires distinct repetitions; a single uncertain reading
does not supply repeatability.

For the largest absolute error `max_i |x_i-r|`, the minimum is
`max(0,(max(l_i)-min(u_i))/2,max(l_i)-U,L-min(u_i))`, and the maximum is
`max(max(u_i)-L,U-min(l_i))`. The lower formula is the smallest error `e` for which
`[L,U]` intersects every expanded reading interval `[l_i-e,u_i+e]`. Thus one
shared reference cannot move separately for each reading or become more precise
as the number of repetitions increases. Cartesian bounds enclose any correlation
consistent with the supplied intervals; additional dependence constraints can
make them conservative.

The code uses exact rational arithmetic after strict JSON decoding. Integers
remain exact; floating inputs mean their represented binary values, not exact
decimal quantities. Integer measurement units are useful when they match the
instrument's resolution. Do not derive bounds merely by rounding a point estimate.
The 60 constructed enumeration cases evaluate all half-integer combinations in
their declared small boxes and independently check both extrema. They are software
controls, not empirical calibration or a proof of every physical premise.

## Use the implemented audit

```sh
python -m nisayon.instrumentation repetitions.json --kind repeatability --out review.json
```

The input has schema `nisayon.instrumentation.repeatability_input.v1` and exactly
`schema`, `contract`, `reference` and `attempts` fields. A complete constructed
[input](../../work/research/frontier-qualification-2026-12-03/local-controls/within_bounds.input.json)
and [output](../../work/research/frontier-qualification-2026-12-03/local-controls/within_bounds.output.json)
show the format. Their identities and numbers are test fixtures, not laboratory
calibrations or measurement requirements.

The contract fixes protocol/configuration identities, measurement and reference
identities, 2–1,000 unique planned trial IDs, maximum absolute error and maximum
spread. Each identity includes measurand, unit, frame, method and calibration
digest. Each attempted trial retains its ID, configuration digest and complete
`BoundedObservation`, including raw digest and status. The reference can use a
different method and calibration, but must express the same quantity, unit and
frame. Changed configurations or calibrations require separate analyses.

An omitted planned trial is listed as missing. Explicit `missing`, `unmeasured`,
`occluded`, `sensor_invalid`, `out_of_distribution` and `abstained` states remain
distinct. Their bounds cannot contribute a zero or a successful repetition.
Duplicate or unplanned IDs and semantic substitutions invalidate the packet.

`within_declared_bounds` requires every planned reading and the reference to be
observed, with both upper extrema at or below their limits. A lower extremum
above its limit is `violated`, even if another planned trial is missing. Otherwise
the outcome is `unresolved`. Malformed input is `invalid`. Exit 0 means the finite
declared bounds were met; exit 1 includes unresolved/violated/invalid packets;
exit 2 means an invocation or file error. Existing output cannot be overwritten.

The report binds input bytes and retains the declared observation/calibration
identities. It does not authenticate those identities, locate the original raw
files, establish physical independence, or prove that the plan preceded collection.
Use the existing qualification SDK to retain original captures, calibration,
configuration, protocol and implementation as named dependencies. A changed pad,
mount, reference or measurement method needs its affected checks repeated.

For Braude, measure a stable check standard under unchanged conditions before
using the instrument to interpret task repetitions. A changing object position
or deforming pad is a different measurand; it is not automatically a gauge study.
Choose limits from the actual experiment before inspecting its outcomes. Keep
calibration, exposure/clock, mounting, drift and full acquisition/reset costs in
the physical packet. Population inference, pad effects and selective-test savings
remain separate experimental questions.
