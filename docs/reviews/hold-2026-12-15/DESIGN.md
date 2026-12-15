# N118 · Can the planned recorder miss a consequential excursion?

15 December 2026. Source `6f8c8ec25eca8aa95da86453259f43ae2d2c9d90`.
The [continuous hold example](../paired-states-2026-12-15/HOLD.md) has
known times. The physical intake still awaits a permitted placement.
This is an offline engineering study. Keep the sealed reserve closed.

Before seeing any new outcome, fix a scalar nonnegative error, an inclusive
maximum T over a continuous hold, an externally justified rate bound L,
ordered disjoint acquisition windows, a simultaneous absolute reading
error r and a maximum number k of lost readings. Use a separate resolution
target m, with 0 ≤ m ≤ T. Can **any** reading record fit both a compliant
history and one with peak above T + m? Can one with peak at most T − m
be confused with a violation? Never relax T for an observed record.

Test the conjecture that the greatest difference in compatible peaks
is 2r + L times the worst distance to a surviving reading. Compare with
explicit omission and endpoint enumeration. Keep the same reporting
channel in both histories. Compare with a calculation ignoring loss and
timing variation and a control charging r once. Supply two possible paths
for a failed resolution target. Assess a fixed plan only.

For a supplied capture, compute the exact peak range over aligned
histories. A sample time may vary within its window. Each sample must
have one time and one value consistent with all others. Preserve an
empty feasible set as invalid. Distinguish a recorded violation from
a gap. Extra losses block positive support. Keep physical decisions open.

Compare with whole-path linear programming, exact small-case enumeration
and N117 at exact times. Exercise endpoints, interior gaps, constant
signals, inconsistent histories, rational boundaries, missing fields,
bad pins, malformed reports, denial of a positive verdict and the
installed CLI. Require agreement with exact answers and verify witnesses.
Retain counterexamples to simpler methods, local cost and failure paths.
No new hardware operation, measurement adapter, selector or cost claim.
