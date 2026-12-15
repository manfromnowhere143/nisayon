# Where does the command deadline apply?

15 December 2026 · Implementation choices extending S05 and S21–S25.
Research cutoff 3 December 2026. Live documentation is implementation
context. These comparisons qualify a local experimental instrument.

## One writer per decision

The [previous timing experiment](../ricci_research/OCCUPANCY.md)
assigned service times. The [earlier receiver](../../examples/qualification/actuator_receipt/run.py)
measured a round trip before advancing simulated occupancy. For this
study an actual controller process and a receiver share an absolute
clock. The plant advances concurrently. A serial I/O thread handles
the receiver exchanges so a slow job can span a scheduled edge.

1. At release *k*, the driver writes the previous command to MuJoCo.
   It captures the current observable packet and prepares a bounded
   continuation from the last admitted torque and fresh joint velocity.
   The receiver owns the admission state. A rejected output cannot
   update it or release the tray.
2. A local socket pair connects one [worker](worker.py) to the
   [receiver](channel.py). The worker receives the observation,
   prior admission state and transport envelope. Only the sensor
   packet, time, intended task and admission state reach the controller.
   The envelope controls the imposed transport wait. No seed, sensor
   generator, simulator truth or evaluation signal enters the solver.
3. The receiver verifies the epoch-bound input digest, tick, flags
   and joint limits. It timestamps publication under the same lock the
   driver uses to select the next command. The worker checks a reply
   bound to its output. Availability is observed only on receipt of a
   subsequent ready message. The three stamps can straddle a deadline.
4. Validation must finish by the nominal edge at *k + 1* inclusive,
   even if the simulator wakes late. Under immediate dispatch, availability
   must be observed by the nominal release, even if the driver wakes later.
   No output gains extra admission time from scheduler slippage.
   The [queue comparison](DISPATCH.md) changes the start rule explicitly.
5. The driver integrates ten 2 ms steps per period with the prior torque.
   It hashes the actual simulated actuator forces at all ten steps.
   The evaluator sees the full state. The receiver clocks never turn
   those forces into hardware measurements.

The sensor pipeline has 4 ms of simulated delay. Release zero has
no prior reading. At subsequent releases the observation is 4 ms old
on that clock, hence 24 ms at the intended command edge. The fresh
[replay](transfer.py) checks the packet tick, acquisition and delivery
times. A fallback uses current velocity but can depend on a much older
admitted torque. The host times from wake and from nominal release
answer different questions. Adding simulated sensor age to a host
timer does not measure a physical pipeline.

The trusted components are the local code, pinned assets, system clock,
numerical libraries and capture process. A digest detects mismatches
against a separately trusted identity. It cannot authenticate the writer.
The receiver trusts the worker's feasibility indication. It does not
resolve the optimization again before admission. A transport exception
invalidates acquisition. Three successive refusals end a simulation
without demonstrating a safe stop.

## Alternatives and evidence

- [Consecutive deadline misses](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECRTS.2020.21)
  and [reaction time and data age](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECRTS.2023.10)
  motivate looking beyond a per-call average. Our three-refusal boundary
  is a property of the existing supervisor. No closed-loop stability
  proof or worst-case execution bound follows.
- [ROS 2 asynchronous controllers](https://control.ros.org/jazzy/doc/ros2_control/controller_manager/doc/running_controllers_asynchronously.html)
  can reuse a prior result during an overrun. Reuse would change this
  experiment's velocity-sensitive guard. Hold the guard fixed and
  compare when to start work. The [previous pending-input comparison](../../docs/experiments/results/command-delivery-2026-12-14/README.md#keep-one-pending-observation)
  already showed that queueing can preserve an opportunity but cannot
  guarantee a usable action. A newly measured response is needed.
- [Real-Time Chunking](https://arxiv.org/abs/2506.07339),
  [FutureRTC](https://arxiv.org/abs/2607.24008) and a
  [six-strategy comparison](https://arxiv.org/abs/2608.01880)
  address continuations for buffered action sequences. This worker
  solves one feedback-dependent torque vector per job. A chunk policy
  changes the object being tested. If added, compare it under matched
  observation age, action horizon and transport costs. None of these
  external systems was benchmarked against G1 here.
- [Python's clock definitions](https://docs.python.org/3.12/library/time.html#time.monotonic_ns)
  distinguish host elapsed time and thread CPU. The host used
  `mach_absolute_time()` and `CLOCK_THREAD_CPUTIME_ID`.
  [Apple's time interface](https://github.com/apple-oss-distributions/xnu/blob/main/osfmk/mach/mach_time.h)
  supplies a native absolute wait. Check the scale and shared epoch
  before invoking it. The [paired wait comparison](PACE.md) tests
  whether reduced wait overshoot survives concurrent control. No spin,
  scheduling privileges, change of solver or additional deadline margin
  was used. Keep the portable wait as the reference. A dedicated
  real-time runtime with independent sensor and latch timestamps is
  still needed for device claims.

## What replay means

The [pure reader](audit.py) checks event order, input binding, availability,
fallback, delayed application, fixture state and outcome under the original
[service rule](../../src/nisayon/engine/contact_rules.py). The driver reads
the previous admission state back into the next worker call. An executed
late job still updates its estimator and solver. A skipped one cannot.

Native replay recomputes the policy and trajectory from reset with the
recorded starts and eligibility. It checks every observation, issued
and scheduled command, simulated drive, integration state and task row.
It never uses a recorded future observation to generate the next action.
Only the separate [diagnosis](LOSS.md) changes the two masks, without
claiming service costs for unobserved jobs.

These are source-local experiment adapters. Their 800-step histories
have their own verification code. The original `Session.export` and
`Session.resume` contract remains unchanged. Neither branching nor
replay belongs inside the 20 ms loop.
