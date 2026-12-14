# Every pair can pass while the three lifts cannot

I changed when a frozen recurrent policy sends its seven-component
command to the simulated Panda. I wanted fewer updates without losing
a lift or finishing later on any reset. A setting that worked on the
first three resets failed the next test. I then asked whether any fixed
setting could meet the requirements on those 32 resets.

**No fixed threshold in the tested family can.** Three resets suffice
to rule them all out. Each pair has at least one setting that meets
the original rule for that pair. Even allowing slower completion
within three seconds cannot resolve the conflict across all three.

Run the following from this source revision. The review uses the
standard library and the five pinned archives. It executes no policy.

```sh
uv run --frozen python -m examples.qualification.lift_threshold.check
```

In a [separate follow-up](ORDER.md) I let the sender choose once from
an imperfect copy of the first command. Allowing an intermediate
setting resolved a conflict that looked like a need for greater
precision. The follow-up has its own packet and 85 additional runs.

## The three resets

Each entry gives calls and full-vector updates. A miss consumes all
60 calls. Labels A through D refer to exact binary64 values. The
triple was identified after inspecting the larger development panel.
I [fixed four settings](TRIPLE.md) before the twelve direct checks.

| Setting | 220021 | 220026 | 220029 | Pair meeting the original rule |
| --- | ---: | ---: | ---: | --- |
| Always send | 43 / 43 | miss / 60 | 47 / 47 | Reference |
| A · 0.014635812491178513 | 43 / 43 | miss / 60 | 47 / 46 | 21 and 29 |
| B · 0.01640268601477146 | 43 / 42 | miss / 60 | 47 / 46 | 21 and 29 |
| C · 0.023789018392562866 | 46 / 44 | 40 / 38 | 47 / 45 | 26 and 29 |
| D · 2.0 | 43 / 22 | 41 / 21 | miss / 30 | 21 and 26 |

At C the controller holds its previous input twice on 220021. The
changed trajectory takes three extra calls. Two holds leave **one
more update** than before. An aggregate saving can hide that cost.

These four settings supply witnesses for pairs. The impossibility
argument needs the earlier path evidence over the **whole** range.

* Failure paths on 220026 exclude every setting except
  [0.023789018392562866, 0.029049783945083615] and the isolated value
  2.0 on the binary64 lattice.
* On 220021 the interval [0.02035301923751831, 0.029571443796157833]
  requires 44 updates where always-send used 43. It contains the
  whole first opening.
* At exactly 2.0 the lift on 220029 misses the deadline. This last
  value needs its own check. The immediately preceding binary64 value
  can produce a different command.

A setting for each pair and one setting for all three are different
requirements. The passing sets can be disconnected. No pairwise rule
for intervals applies to their unions. This is a deterministic
simulation result for this sender. It says nothing about all possible
communication rules or the physical task.

![The transfer conflict, with separate marks for the small opening and exactly 2.](conflict.svg)

## Why exactly 2.0 matters

I checked two direct trajectories of reset 220026 at adjacent
representable settings. The first 29 calls agree. At call 30, the
last issued gripper input is −1 and the new proposal is +1. This
component alone reaches a difference of 2. The comparison is strict.

| Threshold | Call 30 | Maximum cube height | Result |
| --- | --- | ---: | --- |
| 1.9999999999999998 | Send the new vector | 0.828763 m | Miss after 60 calls, 31 updates |
| 2.0 | Hold the old vector | 0.841394 m | Complete on call 41, 21 updates |

Even the post-step cube height on call 30 is identical. The later
motion separates. The entire seven-component input changes when the
trigger fires, so this comparison cannot isolate the mechanical
effect of the gripper. Rounding both settings to the same number
would erase the distinction that starts the two futures.

The [regression test](../../../../tests/engine/test_action_regions.py)
compares `evidence/edges/8.json` in the [delay packet](delay.nisayon.zip)
with `evidence/triple/10.json` in the [direct checks](triple.nisayon.zip).
The last trajectory also agrees with the original alternate schedule.

## What a single trajectory can establish

The policy proposes a clipped vector of seven normalized inputs at
20 Hz, including during a hold. The first call and the call after
any hold must send. On all other calls, let Δ be the largest absolute
component change from the last vector sent. Send when Δ > d. Equality
repeats that input. A repeated command can still change the controller
state. In particular the [Panda gripper](https://github.com/ARISE-Initiative/robosuite/blob/v1.4.1/robosuite/models/grippers/panda_gripper.py)
updates an internal value. The simulator advances at every call.
The [native Lift test](https://github.com/ARISE-Initiative/robosuite/blob/v1.4.1/robosuite/environments/manipulation/lift.py)
is the first post-step cube height strictly above 0.8 + 0.04 m.
I used the native floating-point comparison. This three-second deadline
belongs to this experiment. The historical 400-step protocol is unchanged.

For the observed path intersect these constraints with [0, 2].

* Every hold requires d ≥ Δ.
* Each voluntary send requires d < Δ. The last allowed setting is the
  preceding representable value. A compulsory send adds no constraint.

The result is one closed interval on the binary64 lattice. Assume
identical initial state, exogenous inputs, arithmetic and execution,
and that the threshold acts **only** through the decision above. By
induction, the same prefix gives the same next proposal. Any setting
in the interval makes the observed choice and gives the same next
state. Conversely, outside it a first choice must differ. From there
I rerun the closed loop. I never assess a new action against an old
future. The interval is exact for the recorded send history. Other
histories can lead to the same task outcome.

The [reader](../../../../src/nisayon/engine/lift_regions.py) recomputes
the choices, applied vectors, completion and cost. Neighboring paths
must agree through the first proposal where updates differ. Every new
discovery path was checked in another process at its upper endpoint
using a direct NumPy sender. I compared the full rows, including sampled
state, policy input and recurrent-state digests. These are consistency
checks. They do not prove a complete physical state, a faithful capture
or deterministic behavior on another machine. The [MuJoCo state
documentation](https://mujoco.readthedocs.io/en/3.2.7/programming/simulation.html#simulation-state)
explains why reset and numerical details matter.

## How the result changed

1. **Find a useful setting.** The [first plan](DESIGN.md) records a
   discarded gripper-only pilot. The gripper was almost saturated.
   I then partitioned the full action rule into 34, 34 and 32 paths
   on resets 0, 3000 and 3001 respectively. Their intervals induce
   98 regions across the three, 18 of which met the rule. Success on
   3001 switched 11 times as the threshold increased. A search that
   assumes success is monotone could discard working settings.
2. **Hold the choice fixed.** The best region was
   [0.04645225405693054, 0.0476769208908081]. Its lower endpoint
   completed the lifts in 44, 43 and 41 calls with 107 updates.
   The best direct grid setting, 0.03125, needed 113 updates in the
   same 128 calls. Always-send used 147 calls and missed 3001.
   Sending on alternate calls used only 68 updates but delayed reset
   0 from 44 to 48 calls. The choice rule protects each reset.
3. **Test on further resets.** I [fixed the comparison](TRANSFER.md),
   [reserved 32 development resets](frozen-suite.json) before running
   them and rotated arm order. Each arm completed 31. Nine earlier
   completions saved exactly the ten calls lost on six slower ones
   under the chosen setting. The mean call count hid every delay.
4. **Try to falsify the entire family.** I designed the
   [exclusion search](EXCLUSION.md) after seeing the test. The old
   failures left three gaps. I ran 27 additional paths and checked
   all 27 upper endpoints. Of 56 violating trials, 28 suffice to
   rule out every setting. No smaller subset of those intervals
   suffices. The [verifier](../../../../src/nisayon/engine/threshold_cover.py)
   checks a matching set of points, no two covered by any one
   available interval. An endpoint sweep also checks the union.
5. **Remove delay as an explanation.** The subsequent
   [sensitivity check](DELAY.md) needed 14 further paths and 14
   endpoint checks. There was no finite delay witness, even allowing
   the entire deadline. The triple alone has 39 violating paths
   under this weaker rule. A minimum of 38 of their intervals cover
   [0, 2]. These minima concern different sets and obligations.
   Neither minimizes experiments or identifies a unique triple.
6. **Challenge the three-reset explanation.** The twelve direct runs
   at the top established all three pair witnesses. The contradiction
   uses the earlier paths alone. The new pair tests cannot fill a hole
   in it. This is an inclusion-minimal conflict on those three resets.
   I did not test whether a different pair among all 32 also conflicts.

## Matched comparison

All four arms used the same policy, task and 32 resets. Later counts
compare resets completed by both arms. A missed lift consumes 60 calls.

| Sender | Complete | Updates | Calls | Later / paired completions | Missed reset | Trial wall seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Always send | 31/32 | 1,392 | 1,392 | 0/31 | 220026 | 23.66 |
| Alternate | 31/32 | 709 | 1,408 | 18/30 | 220029 | 22.73 |
| Grid choice | 31/32 | 1,226 | 1,398 | 5/31 | 220026 | 23.14 |
| Region choice | 31/32 | 1,085 | 1,392 | 6/31 | 220026 | 24.31 |

Alternate sending gained 220026 and lost 220029. The other two choices
kept the same missed lift as always-send. **None qualified.** These
are local development conditions. The assignment history prevents
counting them again as fresh. It supplies no statistical independence,
external owner evaluation or future-population bound.

The [ordinary script](../../../../examples/qualification/lift_threshold/ordinary.py)
uses the same traces. It encodes nonnegative binary64 values as ordered
integers with an exclusive end and solves interval coverage by shortest
chains. It agreed on the command arithmetic and outcomes across all 488
episodes, the first choice, both minimum counts and the pair witnesses.
That is a tie with an equally informed calculation. The fixed grid
uses fewer search trials, but cannot establish coverage between its
19 points. Computing the 100 initial representatives took 57.07 trial
seconds against 31.24 for 57 grid runs. Checking the first 100 upper
endpoints took another 56.96 seconds. I found no execution cost
advantage over ordinary scripts.

## Work and scope

| Packet | Episodes | Policy calls | Wall s | Process CPU s | Setup s | Reset s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Primary](lift.nisayon.zip) | 266 | 12,075 | 162.55 | 208.85 | 9.59 | 60.04 |
| [Transfer](transfer.nisayon.zip) | 128 | 5,590 | 97.49 | 113.97 | 3.55 | 38.40 |
| [Exclusion](exclusion.nisayon.zip) | 54 | 3,090 | 46.64 | 60.06 | 6.15 | 14.87 |
| [Delay](delay.nisayon.zip) | 28 | 1,652 | 30.06 | 39.26 | 6.08 | 8.58 |
| [Triple](triple.nisayon.zip) | 12 | 577 | 15.86 | 18.60 | 4.23 | 4.20 |
| Total | 488 | 22,984 | 352.60 | 440.74 | 29.59 | 126.09 |

Setup and reset times are already inside the phase wall times. CPU time
can include several threads. The first packet includes 100 discovery
runs, 100 endpoint checks, 57 grid trials, six schedule controls and
three repetitions of the choice. All assigned trials in the five
packets returned rows. There were no interrupted trials or retries.
The totals exclude shell startup, environment provisioning, separate
export and review, and the earlier three discarded pilot runs
(49.17 s including cold imports). The original cached-only install
lacked packages. Completing the pinned simulation environment took
about 14.5 s. The policy was already cached locally. Human effort,
owner integration and deployment costs remain unknown. Update counts
cannot establish saved compute, network traffic or energy.

I used the [original checkpoint with a translated configuration](../../ASSETS.md)
on macOS 14.4 arm64, CPython 3.12.13, MuJoCo 3.2.7, robosuite 1.4.1,
robomimic 0.3.0, Torch 2.5.1 and NumPy 1.26.4. Torch used one CPU
thread and deterministic algorithms. The published model performance
on the older stack is outside this comparison. See the
[commands](../../../../examples/qualification/lift_threshold/README.md)
and [installation checks](INSTALL.md).

## Where the argument comes from

[Hirche and colleagues](https://skoge.folk.ntnu.no/prost/proceedings/ifac2005/Fullpapers/03384.pdf)
study change-triggered transmission and reconstruction in teleoperation.
[TempoRL](https://proceedings.mlr.press/v139/biedenkapp21a/biedenkapp21a.pdf)
learns when to repeat actions. [Kesper and Trimpe](https://proceedings.mlr.press/v211/kesper23a/kesper23a.pdf)
study learned communication decisions. Here the policy still runs at
every tick. None of their control or performance guarantees transfers.

[DART](https://pxzhang.cn/paper/concolic_testing/pldi2005.pdf) uses
constraints collected on an execution path. [Balcan and colleagues,
Lemma 3.4](https://proceedings.mlr.press/v80/balcan18a/balcan18a.pdf)
partition parameter settings by branching behavior in a different
algorithm. [Counterexample-guided synthesis](https://people.csail.mit.edu/asolar/papers/thesis.pdf#page=71)
and [greedy interval covering](https://courses.cs.washington.edu/courses/cse421/22au/section/section03-solutions.pdf)
are established techniques. I used their ideas in a one-parameter case
where each executed branch yields directly checkable bounds. The result
here is the measured conflict in this Lift setup. A state-dependent
sender is a different family and needs a separate test.
