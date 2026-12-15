# Does lower command-write latency survive fresh sensor noise?

15 December 2026 · Bounded timing follow-up on the same development Mac

The first two staged runs reduced the median delay, with one observed
late validation in the second. Finish the [six-run comparison](PACE.md)
first. Proceed only if both staged runs finish and beat the corresponding
select run on median and 99th percentile latch lag. This follow-up is
about write latency. No change to the controller or the previous
command-delivery confirmation protocol is eligible here.

Freeze the reader, producer and criterion before drawing three new
sensor seeds from the upper half of the unsigned 32-bit range. Record
them together before the first run. Keep the same 150 g task and
20 ms deadline. Each block starts three fresh workers and plant resets
with that block's seed. Rotate select, Mach and staged waits so that
each method occurs once in each position. Keep all results, including
any losses. Use no held or reserved conditions.

Score every trajectory through inspection. Require a common initial
state and first observed sensor packet within a block and different
packets between blocks. Recompute histories under the recorded schedule.
For the timing comparison require all nine completions and smaller
staged median and nearest-rank 99th percentile latch delay than **both**
alternatives in every block. A loss or tie prevents that conclusion.
Report the maximum, driver CPU and late jobs separately. Report any
completion difference independently. A ceiling tie cannot show a task
advantage. Do not infer independence of host load, tail guarantees,
transfer to a target robot or a population effect from three blocks.
