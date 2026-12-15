# Which measurements could distinguish the explanations?

N122 already paid for one thread CPU reading on either side of each
control computation. A second clock gives us a direct test. An assigned
wait can occupy the worker while consuming very little of its thread's
CPU. An assigned calculation can occupy it for the same elapsed time
while consuming nearly the whole interval. Either can be preceded by
a late dispatch. Find the deadline crossing before choosing a remedy.

## Where to measure

[BA-TRACE](https://arxiv.org/abs/2609.19699v1) follows work through
middleware boundaries. [ros2_tracing](https://arxiv.org/abs/2201.00393v4)
and its [implementation](https://github.com/ros2/ros2_tracing) provide a
Linux tracing alternative for ROS 2. Our Mac runs two local processes
over a socket. The [reader](review.py) can use the existing job identity,
check spans against the enclosing events and retain incomplete exchanges.
The [trace comparison](DIAGNOSIS.md#what-extra-tracing-cost) measures
the additional work on this system.

[PonyTail](https://arxiv.org/abs/2610.04615v1) investigates outlying
service times. A job can also lose its chance before service begins.
Our [diagnostic](diagnose.py) sees the worker's
[thread CPU time](https://docs.python.org/3.12/library/time.html#time.thread_time_ns)
and elapsed time, including the earlier stages. A gap between these
clocks cannot distinguish a blocked thread from a runnable thread
waiting to execute. [Instruments](https://developer.apple.com/videos/play/wwdc2026/268/?time=1452)
can investigate this distinction. We had no working xctrace backend
on the acquisition host. The extra [native thread identifiers](https://docs.python.org/3.12/library/threading.html#threading.get_native_id)
identify threads within a run. They establish no kernel scheduling cause.

## Which work can yield?

The current command must be checked before selection. The historical
[archive check](archive.py) can yield between files after the current
receipt. All schedules hash the same bytes using
[SHA-256](https://docs.python.org/3.12/library/hashlib.html).
One long operation, a fixed number of files and a measured time budget
answer different questions about that worker. The fixed rule requires
no clock estimate. The time budget responds to variations in bytes and
available time. We compare both against doing all the work at once.

[Guo and colleagues](https://userweb.cs.txstate.edu/~k_y47/webpage/pubs/rtss23.pdf)
derive usable slack from worst-case response times. We have no such
bounds on this host. A 14 ms cutoff leaves an intended 6 ms reserve
and can overrun during a file. [LITHE](https://arxiv.org/abs/2603.07442v1)
separates Python and native control on Linux. Moving work to another
process or a separate core changes the resource comparison. That
alternative remains open if a real competing workload appears.

[Adaptive Handling of Deadline Misses via Stochastic MPC](https://arxiv.org/abs/2610.18361v1)
models how control should respond to late results. Our first test holds
the controller constant. The small number of observed stops cannot
identify a transferable delay distribution through contact transitions.
The [frozen comparison](SHARING.md) scores the actual task through
inspection and makes the second obligation explicit. None of these
papers establishes which schedule works for Ricci.
