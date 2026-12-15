# Is it worth leaving the worker idle before a reservation?

15 December 2026 · Follow-up after the two measured B stops

A separate review of the modeled schedules proposed withholding a
job just before a planned reservation. Test that rule on the actual
software path. Compare the usual no-queue rule and the
[one-pending-input alternative](../../src/nisayon/engine/pending_delivery.py).
All three use the same staged driver wait, sensor access, solver,
single worker, local fallback, receiver validation and absolute edges.
Every late result is discarded. Every begun worker update persists.

Use the two B reservations at 226 and 228. A protected worker omits
an otherwise possible start at 225 or 227, even if the anticipated
slowdown never arrives. It cannot observe future service time.
A pending worker retains the current observation until it can dispatch
or that input's original edge expires. The plant never waits for an
acknowledgment. A new release supersedes an expired pending input.
No priority increase, faster solver, second worker or additional budget.

Cross the real transport hold from case B with a control that never
holds, keeping the same labels. Use seed 11 in order eager, protect,
pending under the hold and in reverse order without the hold. Draw
one new sensor seed after freezing the code and schedule. Reverse
the complete sequence for that second block. No previous seed or
reserved frame. Keep all 12 attempts, including expirations, missed
deadlines and incidental host delays. Time the entire path through
withdrawal and inspection. Reproduce each result under its measured
starts and admissions. Check the common prefix before interpreting a
change in motion at the intervention.

A task advantage over both alternatives requires more held completions
than each, no loss on either clear control, and comparable prefixes.
A tie with pending defeats that claim. Distinguish a gain against eager
dispatch from a gain against both. Count omitted updates when the
forecast was wrong. The hold imposes a lower bound of 30 ms on a
result before dispatch from the worker. Its location and the reservations
are known. No inference about unknown outages, learned selection, other
reservation pairs, devices or real-time qualification follows.
