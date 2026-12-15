# Which tracker reading could settle a hold?

**Establish the owner's decision before inspecting another outcome.**
Record the current action, the alternatives, the applicable requirement
and the result that would change the action. Record the actual decision
afterwards. A measurement that changes our information may leave the
engineer's decision unchanged.

There's a second question for the [placement request](../decision-2026-12-15/EXTERNAL.md#smallest-request-to-the-record-owner).
Does the requirement apply at a stated instant, at prescribed sample times,
or throughout a hold? Only the third interpretation needs the calculation
below. Check recovery and the next operation against their own requirements.
Preserve original assignments and failures. A hold ending at the first
placement says nothing about a later placement.

## Before asking for more data

Consider a **constructed example** in arbitrary units. A placement must
remain within error 1 from time 0 through 4. Its error is zero at both
ends. Suppose a validated bound limits change in error to one unit per
unit of time.

| Additional evidence | Compatible peak error | Verdict on this hold |
|---|---|---|
| None | 0 to 2 | Unresolved |
| Error at time 2 lies in [0, 0.1] | 0 to 1.05 | Unresolved |
| Error at time 2 is exactly 0 | 0 to 1 | Supported |
| Error at time 2 lies in [1.1, 1.2] | 1.1 to 1.6 | Violated |
| Error at time 2 is 3 | No such history | Invalid |

A flat trace and a triangle with its peak at time 2 both match the
endpoints. One trustworthy lower bound above 1 during the required hold
refutes this maximum-error requirement. A missing interval elsewhere
does not erase that witness, provided its assignment, time and validity
are established and at least one history remains possible. For a release
decision, other obligations and evidence requirements still apply.

## Exact result for one conditional model

Let e(t) be the nonnegative scalar placement error over a closed hold
[a,b]. At known instants tᵢ in the hold suppose simultaneous hard bounds
lᵢ ≤ e(tᵢ) ≤ uᵢ are justified, with at least one reading. Assume
|e(t) − e(s)| ≤ L |t − s| with known L ≥ 0. For exactness take **all**
such functions as possible. This is a scalar envelope calculation related
to [McShane–Whitney extensions](https://arxiv.org/abs/1804.06757v5).

```text
lower(t) = max(0, maxᵢ (lᵢ − L |t − tᵢ|))
upper(t) =        minᵢ (uᵢ + L |t − tᵢ|)
```

Every admissible history lies between these two functions by the rate
bound. Both envelopes satisfy that same rate bound. If any lower sample
limit exceeds upper(tᵢ), the history set is empty. Otherwise upper fits
all observations, so lower ≤ upper everywhere and lower also fits.
Both are attainable. The smallest possible peak is maxᵢ lᵢ. The largest
is the maximum of upper. At successive reading times with tightened upper
values A and B and spacing d, all earlier cones rise at rate L and all
later ones fall at rate L. Their minimum peaks at (A + B + Ld)/2.
Include the hold endpoints, even when no reading was taken there.

For an inclusive maximum T, support requires the largest possible peak
to be ≤ T. Violation requires the smallest possible peak to be > T.
Otherwise the two envelopes give opposing witnesses. Where the true
model has additional constraints, an outer envelope can still establish
a bound. Its opposing witnesses need separate feasibility checks.

## Can one more observation suffice?

Let G be the times where upper(t) > T. A consistent new reading at s with
upper limit u establishes conformance exactly when
`u + L sup(t in G) |s − t| ≤ T`, for nonempty G. This follows by taking
the minimum of the old upper envelope and the new cone. Its largest
required distance is at least half the span of G. For the four-unit
example G = (1,3), so only a zero upper limit at the midpoint can work.
Extend the same example to six units. Now G = (1,5). Even one perfect
zero anywhere cannot certify the hold. A decisive observation of a
violation is still possible. These are limits on this question, with
no proposed change to the robot or sampling policy.

## Conditions for use

Ask for the original timed trajectory and its gaps, measurement aperture,
synchronization, registration and error budget. A rate bound needs
independent justification for the actual error under the applied
configuration, including recovery. Finite differences alone cannot
establish it. Without such a bound or another continuous reference, two
accurate endpoints leave intermediate motion open. For a sampled predicate
check the assigned samples directly.

[Woodside et al.](https://www.nist.gov/publications/evaluation-methods-assessing-robot-kinematic-model-accuracy-presence-noise)
separate systematic error from repeatability and metrology noise.
[JCGM 106:2012](https://www.bipm.org/documents/20126/2071204/JCGM_106_2012_E.pdf)
treats decision rules with measurement uncertainty and risks. A pointwise
95% interval is insufficient for the simultaneous hard bounds used here.
Shared bias, uncertain sample times, interval-averaged readings, invalid
frames or restrictions on motion require their own joint model. No
tracker performance, owner threshold or physical speed is inferred.

## Arithmetic check

Run `.venv/bin/python -I docs/reviews/paired-states-2026-12-15/hold.py`.
[The calculation](hold.py) checks the five rows above and the six-unit
control with exact fractions. A separate enumeration tracks every
attainable pair of current value and peak at half-unit times, with
half-unit values. On a four-unit hold it tests rates 0 and 1, four
time patterns and every nonnegative integer interval with endpoints
through 3. The extremal histories on these grids attain their peaks
on the lattice. Cone intersections occur at integer or half-integer
times for unit slopes and integer intercepts. Straight lines between
consecutive lattice values give admissible continuous histories.

All **4,220** extrema or empty sets agreed. At limit 1, the calculation
found 410 supported, 1,636 violated, 888 unresolved and 1,286 invalid
constructed cases. The local check took 0.15 seconds. These counts
describe an enumerated grid. No owner or robot observations enter it.
