# Can the recorder settle a continuous hold?

**In this example, improving the sensor alone cannot solve the problem.**
The first sample can go missing. The next can arrive 21 ms into an
80 ms hold. Even with exact readings, the error could change by 21 units
before anyone observes it. The engineer needs to distinguish peaks
that differ by more than 16 units.

The [plan](plan.json) and [capture](capture.json) are constructed
examples. Every surviving reading is 32, at 21, 41, 61 and 80 ms.
The allowed reading error is 2. The true placement error can change by
at most one unit per millisecond. It must stay at or below **30**.

| Possible true error, with t in ms | At the four readings | Peak | Meets 30? |
|---|---:|---:|---|
| 30 throughout | 30 | 30 | Yes |
| The larger of 34 and 55 − t | 34 | 55 | No |

The same record fits both histories. The [reader](../../../src/nisayon/instrumentation/hold.py)
returns the exact peak range **[30, 55]** and leaves the hold unresolved.

## What would change the recording plan?

At this precision, **every instant must be within 12 ms of a surviving
reading** to guarantee the requested resolution. This includes the first
and last instant. The table compares fixed plans with point samples at the
two ends of the hold. Interior samples have the stated timing uncertainty.

| Planned spacing | Interior timing | Allowed losses | Farthest instant from a reading | Largest hidden peak difference | Meets 16? |
|---|---|---:|---:|---:|---|
| 20 ms | Exact | 0 | 10 ms | 14 | Yes |
| 20 ms | ±1 ms | 0 | 11 ms | 15 | Yes |
| 20 ms | ±1 ms | 1 | 21 ms | 25 | No |
| 10 ms | ±1 ms | 1 | 11 ms | 15 | Yes |

The last row is an illustrative alternative with nine planned readings
instead of five. It can tolerate one loss and up to 2.5 units of reading
error at the stated resolution. No claim of optimal placement or cost
follows. Counting the sensor error only once in the second row gives 13.
That shortcut would promise a resolution of 14 when 15 is attainable.

**Resolution never increases the tolerance.** A sufficient plan can still
produce an ambiguous result near the limit. Conversely, the five-slot
plan can settle a particular hold. With all five readings equal to 18
and the full ±1 ms uncertainty above, the largest possible peak is 31.
With evidence of acquisition at exactly 0, 20, 40, 60 and 80 ms the
largest possible peak is 30. The [test](../../../tests/instrumentation/test_hold.py)
changes only the acquisition bounds. Substituting nominal times would
create an unsupported pass.

## Run the example

From the source root, use the locked Python environment. Both examples
intentionally exit **1**. The first reports `plan_insufficient` and the
second reports `unresolved`. The saved report should replay identically.

```sh
d=docs/reviews/hold-2026-12-15
c=3ca55f39b0939dae72e3060bb5632254a03690a4a701bbcf30efa25c72421b60
p=fd27e100aaee412880d457a690a2c1161ae3cf71529df77a8e7a382462b0b1f3
s=d3d09a4a6c4110b22bda7323ea34a97a60b454cac2e16cc876e3ee477bac2f97
out=$(mktemp -d)
uv run --frozen python -m nisayon.instrumentation --kind hold "$d/plan.json" \
  --contract-sha256 "$c" --capture-sha256 "$p"
uv run --frozen python -m nisayon.instrumentation --kind hold "$d/capture.json" \
  --contract-sha256 "$c" --capture-sha256 "$s" --out "$out/result.json"
uv run --frozen python -m nisayon.instrumentation --kind hold "$d/capture.json" \
  --contract-sha256 "$c" --capture-sha256 "$s" --verify-report "$out/result.json"
```

For a new case, fix the owner's decision, continuous requirement, hold
identity, applied configuration, frame, method, calibration, clock evidence
and physical rate evidence before viewing results. Pin the contract with
`nisayon.engine.io.digest(packet["contract"])`. Obtain the SHA-256 of
the **whole file's original bytes** separately for each plan or capture.
Both expected hashes need a trusted source outside the submitted file.
Example references identify constructed inputs. The reader cannot check
that an upstream measurement occurred or that its bounds are justified.

Use integer magnitudes in a declared unit and nanoseconds relative to the
hold start. Encode the rate as `max_change / per_ns`. Use 1 to 4,096
ordered, disjoint closed windows and files up to 2 MiB. With `capture: null`
the reader evaluates only the plan. For a capture, record every assigned
slot once, with an observed value, time interval inside its window and
unique raw slice digest, or an explicit unavailable status with null time
and value. All unavailable states count against the loss allowance.
The report preserves the individual reasons. Fractions use numerator
and denominator. A null permissible error or distance means that changing
only that quantity cannot meet the resolution.

| Reader status | Meaning |
|---|---|
| `plan_sufficient` or `plan_insufficient` | Whether this design guarantees the requested resolution |
| `invalid` | Malformed, mismatched or inconsistent evidence, or failed report verification |
| `violated` | At least one history exists and every compatible history exceeds 30 in this example |
| `within_declared_bounds` | All histories satisfy the limit and losses stay within budget |
| `unresolved` | No usable samples, opposing histories or excess loss without a proved violation |

The CLI returns 0 for a sufficient plan or a hold within bounds, 1 for
the other findings and 2 for invocation or file errors. Check the status
and origin even on exit 0. Verification recomputes every field and retains
the original finding. `physical_decision` stays `unresolved`.

## Why the distance threshold is exact

Let the true nonnegative scalar error e on [0,H] satisfy
|e(t) − e(s)| ≤ L |t − s|. Take all such functions as possible. A reading
y differs from e at its actual instant by at most r. Treat all choices
within these simultaneous bounds as possible, including either error
sign. No probability or independence assumption is needed.

Index n windows [aᵢ,bᵢ] from zero. Any k < n samples can be lost. Write
D for the greatest distance from any instant to the nearest surviving
reading, across all permitted timings and up to k losses.

```text
D = max( b[k], H − a[n−1−k],
         (b[i+1+k] − a[i])/2  for 0 ≤ i < n−1−k )
W = 2r + L D
```

Before the first retained reading, lose the first k and use the latest
possible time of the next. Reverse this argument at the other end.
An interior gap can span at most k omitted readings. Widen it by moving
the left reading to its earliest time and the right one to its latest.
Its midpoint is farthest from either. If there is only one survivor,
only the two edge terms apply. Each candidate can occur.

**W is the largest difference between the true peaks of two histories
that could give the same record.** At the higher peak some retained
reading is within D in that history. Its value y bounds this peak above
by y + r + LD. The other history reaches at least y − r at its own time
for that reading. Subtraction proves the upper bound even when the two
histories use different times.

To attain W, take an extremal set S of surviving instants and any
nonnegative integer B. Report B + r at each. One history is constant B.
Another is B + 2r + L times the distance to S. Distance changes by at
most elapsed time, so this second history obeys the same rate bound.
The plan report gives the omitted slots, time choices and extremal instant.

With inclusive tolerance T and resolution m between 0 and T, W ≤ m
excludes both ambiguities below. If W > m, the construction exhibits each.

* Set B = T. A compliant hold and one with peak **above T + m** can agree.
* Set B = T − m. A hold with peak **at most T − m** and a violation can agree.

For fixed r and L > 0 require D ≤ (m − 2r)/L. For fixed D require
r ≤ (m − LD)/2. A negative right side rules out even zero error in that
quantity. At L = 0 timing imposes no further restriction if 2r ≤ m.
The reader caps distances at the hold duration. Physical instruments
must round permissible bounds conservatively in their own units.

## How to check an actual record

Use the surviving observations with their **recorded** time bounds
[aᵢ,bᵢ]. Put lᵢ = max(0, yᵢ − r), uᵢ = yᵢ + r. For fixed instants tᵢ,
the [known-time argument](../paired-states-2026-12-15/HOLD.md) gives

```text
U(t) = minᵢ (uᵢ + L |t − tᵢ|)
L(tⱼ − tᵢ) ≥ max(0, lᵢ − uⱼ, lⱼ − uᵢ)          for all i < j.
```

The inequalities are necessary by the rate bound. They make U(tᵢ) at
least lᵢ at every reading, so U itself is a feasible history. Clipping U
above at maxᵢ lᵢ gives the smallest attainable peak. At zero rate,
intersect the value intervals and use any permitted times.

For positive L, compute the earliest feasible prefix times E in one
forward pass. Each new time must satisfy every earlier inequality.

```text
L Eⱼ = max( L aⱼ,
            max_{i<j}(L Eᵢ + lᵢ) − uⱼ,
            lⱼ − min_{i<j}(uᵢ − L Eᵢ) )
```

Omit empty extrema. Choosing each time as early as possible can only
ease later constraints. Induction gives a componentwise earliest sequence.
If Eⱼ exceeds bⱼ no history fits. A reverse pass gives the latest times
F for suffixes. This enforces one time for each sample across all pairs.
For example, with exact values 0, 6, 0 at times 0, an unknown time in
[1,9], and 10, rate 1 permits each neighboring pair separately. The
middle instant would have to be both at least 6 and at most 4.

For each cut j use E for the prefix and F for the suffix. This can only
widen distances across the cut relative to any feasible sequence, so
the combined sequence fits. At any candidate peak between those two
groups, moving samples this way can only raise their upper bounds.
The maximum there is therefore attained by this combination. In
[Eⱼ₋₁,Fⱼ], the upper envelope is the smaller of two lines

```text
   L t + min_{i<j}(uᵢ − L Eᵢ)
 − L t + min_{i≥j}(uᵢ + L Fᵢ).
```

Clamp their intersection to the gap. Include the hold endpoints for
the two outer cuts. Take the largest answer across cuts. The reported
times reproduce U and its clipped version, witnessing both endpoints.
Interpolation between those two histories gives intermediate peaks.
Running extrema give linear work and storage in the number of slots.
For L = p/q, use coordinates p·time and q·error, double intersections
and return exact fractions. No floating-point tolerance decides a hold.

## What was checked

The [question and comparisons](DESIGN.md) were fixed in `476c75de`.
Run the [comparison](check.py) with assertions enabled. The second
command adds the optional whole-path linear programs.

```sh
uv run --frozen python docs/reviews/hold-2026-12-15/check.py
uv run --frozen --extra simulation python docs/reviews/hold-2026-12-15/check.py --lp
uv run --frozen pytest tests/instrumentation/test_hold.py
```

The [retained run](comparison.json) used Python 3.12.13 on an M1 Pro.

| Comparison | Results |
|---|---|
| Enumerate every permitted loss subset and window endpoint choice for 642 small plans | All distances and worst-case witnesses agreed |
| Enumerate rational sample times and apply the [N117 solver](../paired-states-2026-12-15/hold.py) for 6,912 three-reading cases | Exact agreement on 5,336 feasible and 1,576 empty sets |
| Solve whole-path linear programs for 256 additional seeded cases | 159 feasible, extrema within 10⁻⁸. The same 97 cases were infeasible |
| Two exact readings of 1 at 0 and 1 ns, L = 10⁻¹⁸ per ns | The exact upper peak is 1 + 1/(2·10¹⁸). The numerical program returned 1.0 |

The rational enumeration uses the 1/p time grid induced by the forward
and backward recurrences for integer time and value bounds. The linear
program instead assigns times and true values to all knots, constrains
each chord's slope and inserts a free peak in each gap in turn. Straight
segments attain those constraints. A separate minimization caps all
knots with a common variable. The comparison also reconstructs the two
witness histories for every feasible case. These checks use different
formulations on constructed inputs and share the same model.

In one local run the 256 whole-path comparisons took 0.239 s for the
linear programs and 0.018 s for the exact method including witness
checks. The complete script, including imports, enumeration and both
methods, took 2.38 s elapsed and peaked at 68,026,368 bytes resident.
These measurements exclude installation, collection and human review.
The inclusive boundary case is why this reader uses exact arithmetic.
The numerical comparator uses [SciPy 1.13.1 HiGHS](https://docs.scipy.org/doc/scipy-1.13.1/reference/optimize.linprog-highs.html)
with [its default tolerances](https://github.com/scipy/scipy/blob/v1.13.1/scipy/optimize/_linprog_highs.py).
A rounded maximum alone would approve the last case at tolerance 1.

I also installed the same wheel on Python 3.12.13 and 3.13.14.
Both produced identical canonical plan and capture reports. On 3.12,
the median of five fresh processes reading the capture and saving
the report was 54.46 ms, including interpreter startup. Each report
was checked by a second process. With the file already in memory,
200 calls each gave median times of 0.082 ms for `audit_hold` and
0.123 ms for `verify_hold`. These timings describe the four-reading
example on one machine. No real-time deadline was tested.

## Where the model ends

[Milanese and Novara](https://www.ladispe.polito.it/corsi/Seminar/c3l04/material/MiNo04.pdf)
study identification from bounds on noise and variation.
[Basin and colleagues](https://people.inf.ethz.ch/basin/pubs/rv-imprecise14.pdf)
consider monitoring events with imprecise timestamps. This calculation
also has to cover the unobserved continuous path between events.
[Shihab and colleagues](https://proceedings.mlr.press/v306/shihab26c.html)
study stochastic Lipschitz optimization. The question here concerns
every compatible history under hard bounds. A confidence region would
need its own error model and decision rule.

Check the stated requirement first. Use an assigned-sample predicate
directly if the owner cares only about those instants. For a continuous
hold, a sample average, network arrival time or estimated typical speed
does not establish the required premises. Known shared clock or bias
constraints can shrink the feasible set. Ignoring such dependencies
gives outer bounds if the declared box still contains all possibilities.
Its extremal histories may then be physically impossible. If simultaneous
bounds cannot be justified, leave the physical question open.

The [matched placement request](../decision-2026-12-15/EXTERNAL.md#smallest-request-to-the-record-owner)
still needs a permitted post-compensation tracker record, recovery and
the next placement. No physical rate, independent owner benefit or
economic advantage is established by this study.
