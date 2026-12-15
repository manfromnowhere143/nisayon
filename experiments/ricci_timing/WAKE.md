# Does the wait itself account for milliseconds of latency?

15 December 2026 · Follow-up after viewing the first timed histories,
before benchmarking any wait implementation

The first ordinary run had a median software latch about 2.94 ms after
the nominal edge. The plant missed a deadline even without a deliberate
hold. A wakeup after a wait can consume part of the next period.
This does not explain every delay or identify its cause.

Use only the first ordinary run. Take the positive intervals from
integration finish to the next scheduled edge. Sort and select the
midpoint rank of each of 64 equal bins. Use the same duration for
each implementation in each block. Cycle through all six permutations
and reverse the full schedule on the second pass. Compare the current
select wait, Python sleep and the macOS absolute Mach wait. Measure the
overshoot and calling-thread CPU in integer nanoseconds with a common
clock. Verify the host clock relation before using a raw deadline.
No polling spin or priority change. Keep all samples and fail on early
return. The primary readout is the per-method median. Report the 99th
percentile and maximum as well. Prefer a follow-up under load only if
both median and 99th percentile improve.

This isolates the wait with no simulator or active controller. It cannot
identify how any earlier call was scheduled or qualify a different
implementation in the full control loop. Keep the original producer.
