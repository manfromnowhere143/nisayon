# Bounding the time of a receiver check

One exchange leaves a useful fact even without synchronized clocks.
The sender begins dispatch before validation. It checks the matching
reply afterward. This puts the receiver event inside a closed sender
interval. Assuming symmetric delays would turn an interval into a
point without evidence.

[Patt-Shamir and Rajsbaum](https://groups.csail.mit.edu/tds/papers/Patt-Shamir/STOC94.pdf)
formulate clock synchronization in terms of feasible intervals and
distances on a graph. I used their problem formulation and the discussion
of the graph construction. The calculation here is the path case of
difference constraints. It makes no claim of a new synchronization method.
Nisayon already has [affine calibration](../../../../src/nisayon/instrumentation/clocks.py)
from shared physical markers. Arrival at one end of a channel is a
different event from dispatch at the other. This review needs only
the bracketing order and a declared bound on relative rates.

## The path calculation

Let xᵢ be the validation time in sender units, sᵢ the start of dispatch,
aᵢ the checked acknowledgment and rᵢ the receiver's validation stamp.
All are integer nanoseconds in one epoch per clock. Assume correct
identities, serial jobs, no reset, exact reported integer stamps and
causal transport. The direct evidence gives sᵢ ≤ xᵢ ≤ aᵢ.

The optional rate assumption concerns the reported increments themselves.
For d = rᵢ − rᵢ₋₁ and p parts per billion let b = floor(dp / 10⁹).
Require d − b ≤ xᵢ − xᵢ₋₁ ≤ d + b. The relation can change between
successive pairs. A zero rate tolerance allows an unknown constant
offset. A shared clock additionally fixes that offset to zero.

Start with the first bracket. For each next event, propagate the
previous interval [L, U] to [L + d − b, U + d + b] and intersect with
the local bracket. Reverse the direction in a backward pass. An empty
intersection contradicts the premises. No event is dropped as an outlier.

The integers attainable at each step form a contiguous interval because
sums and intersections of these integer intervals have no holes. By
induction the forward set is exactly the projection of feasible prefixes.
Fixing xᵢ separates the earlier and later constraints. The backward pass
retains precisely those prefix values with a feasible suffix. Each endpoint
therefore has a witness under these assumptions. Endpoints for different
events need not coexist. Time and storage grow linearly with the trace.

Subtract release time. An upper bound at or before the deadline is
within, a lower bound beyond it is overdue, and an interval that straddles
it is unresolved. A missing receipt or reply stays unresolved. A changed
command identity or inconsistent ordering invalidates the evidence.

## Test the premise before trusting the number

The [engine tests](../../../../tests/engine/test_actuator_receipt.py)
enumerate the ten closed subintervals of {0, 1, 2, 3} at each of three
ordered exchanges, with three relative-rate limits. They check all 3,000
cases against every compatible integer history, including empty sets
and values just below a rounding boundary.

The [comparison](../../../../examples/qualification/actuator_receipt/comparison.py) uses the same
local process histories as the study. For each unresolved sender bracket,
it adds preceding exchanges from newest to oldest. It checks the result
against the withheld local alignment only after choosing the window. The
result is the shortest sufficient contiguous history under this model,
conditional on these inputs. Such a history is available only after the
reply. The study never applies this calculation to earlier commands.

At release 573 the allowed interval with one prior exchange was
[19,893,522, 21,655,625] ns. Adding one more gave
[20,609,970, 21,037,573] ns. The shared clock recorded 20,939,167 ns.
This explains the one decision that a single previous bracket missed.
Two previous exchanges happened to suffice on this frame.

The local host shares a clock. Hiding its origin and assuming 100 ppm
does not test oscillator accuracy on another computer. Timestamp placement,
quantization, interrupt latency, clock steps and reset identity require
separate evidence on the target. Without a justified relation keep the
sender bracket. Without identifiable receipts leave delivery unresolved.
