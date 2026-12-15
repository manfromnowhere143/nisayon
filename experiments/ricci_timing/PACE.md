# Can the receiver latch closer to the requested edge?

15 December 2026 · Exploratory follow-up after the [isolated waits](WAKE.md)

On the ordinary job the median software write lag was about 2.94 ms.
In isolation, the native absolute timer reduced the median by 24.5 µs
and the 99th percentile by 33.5 µs versus select. This small difference
warrants a check under load. All three single waits still returned about
2.8 ms late at the median.

Try a second change. Ask the OS to sleep for three quarters of the
remaining time, recompute the remaining interval and do that once more,
then use the original wait to the absolute deadline. If a sleep overshoots
the requested portion by one quarter of that portion, 1/16 of the
original time remains. Two such steps leave 1/256. This is a design
hypothesis, not a bound. Either step can overshoot the deadline.
Record CPU and tail cost. No spin, busy polling or priority change.

Use only the ordinary 800-interval task, same frozen producer and
actual receiver, from fresh reset. Replace only the driver's wait in
a private function instance. Never alter the worker, step size, receipt
checks, physical thresholds, replay logic or global timer. Run select,
absolute Mach, staged, then the reverse. Keep all attempts. Read back
the three arms against the same source and input contract.

To pursue a method further require lower median and 99th percentile
software latch delay in both passes than the corresponding select pass.
Also report worst observed delay, dispatch and validation tails,
unavailable jobs, missed backups, plant overruns, command changes,
thread and process CPU and all task results. Any task loss precludes
adoption. A short local comparison cannot establish a latency bound
or production eligibility.
