# What arrived before the deadline?

N124 · 15 December 2026 · One worker, one pending dispatcher and the
existing digest acknowledgement on every arm

## Development

With a fixed delivery calendar, [trial 10](evidence/controlled/10.json.gz)
ended after 382 intervals. The first PIQP rescue changed the issued
command at 349 and the applied torque at 350. The first OSQP continuation
to pass the checks changed the command at 380. Both completed the
service. Recovering tick 349 changed the later problems, including
those that had ended the original run.

| Earlier trial | Original A | Compute and discard X | First B change | First C change | D from first QP |
| ---: | --- | --- | --- | --- | --- |
| 10 | Stop 382 | Stop 382 | 380 | 349 | Complete |
| [15](evidence/controlled/15.json.gz) | Stop 350 | Stop 350 | 342 | 342 | Complete |
| [6](evidence/controlled/6.json.gz) | Complete | Complete | 380 | 348 | Complete |

B and C finished all three. The [controlled comparison](develop.py)
checks the entire preceding history, current input, estimate, incoming
primal and original result at the first change. Each branch generates
its own subsequent motion and observations. X kept the original
numerical and physical histories on all three resets.

The [five measured development runs](evidence/development.json)
used trial 15's reset. A stopped at 350. All other arms finished,
including X. X lost replies at 338 and 339 in addition to the assigned
loss at 31. Its history had already changed before the first successful
B intervention. A single live difference would have given a misleading
account of why the task finished.

## Fresh comparison

The [plan](PLAN.md) fixed enrollment, order, selection and analysis
before the draw. The [index](evidence/confirmation/index.json) binds
the reset list, sources and all 32 packets. Collection took 450.65 s.
Each packet includes simulator signals, fallback choices, per-job
solver diagnostics and clocks. The [report](evidence/confirmation.json)
retains the veto sequences, state transitions and paired comparisons.

| Arm | Intervals | Vetoes | Longest veto run | Late replies | Missed starts | Fallbacks | Worker CPU s | Driver CPU s | Wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 4,906 | 16 | 2 | 7 | 3 | 26 | 25.07 | 32.29 | 108.45 |
| B | 5,043 | 15 | 1 | 9 | 3 | 27 | 25.86 | 33.26 | 111.68 |
| C | 5,262 | 8 | 1 | 18 | 3 | 29 | 26.68 | 34.78 | 115.55 |
| D | 5,070 | 8 | 1 | 12 | 2 | 22 | 26.03 | 33.19 | 110.72 |

The initial sensor was missing on each reset. Those eight vetoes per
arm carried both `missing_sensor` and `infeasible`. All others carried
only `infeasible`. The longest fallback run was three for every arm.
Veto counts describe computed replies. They omit missing starts and
late commands that qualified. No retry itself missed delivery.
The CPU and wall totals include the worker log exchange at shutdown.
Early stops shorten exposure. The totals cannot rank processing speed.

## Numerical checks

| Arm | Primary solves | Primary iterations | Worst primary row ratio | Second solves | Second iterations | Worst second row ratio | Second qualified / selected / applied |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 4,895 | 564,200 | 3.2524 | 0 | — | — | — |
| B | 5,032 | 575,500 | 3.2522 | 13 | 3,425 | 1.8794 | 6 / 6 / 6 |
| C | 5,251 | 624,025 | 3.2591 | 12 | 233 | 3.12 × 10⁻⁹ | 12 / 12 / 12 |
| D | 5,060 | 110,566 | 1.09 × 10⁻⁷ | 0 | — | — | — |

The ratio divides each violation by its own tolerance and takes the
maximum. It must be at most one. The two solvers do different work
per iteration. B returned three solved, eight solved inaccurate and
two iteration limits on its second attempts. Seven attempts retained
fallback. Every second PIQP solve passed. Each arm encountered its
own subsequent problems. Those counts alone cannot compare solver
accuracy on identical inputs. The [six-problem screen](evidence/screen.json)
makes that comparison.

For B the first applied rescue matched the original timely veto on
blocks 1, 2, 4 and 5. For C it matched on 2, 4 and 5. The [match](evaluate.py)
includes the previous observations, commands, applied efforts, states
and corresponding primary computation. A finished all of those blocks.

## Time charged to the job

Each cell below is the median of eight within-trial medians in ms.
The first five stages of numerical work use jobs with a QP.
Construction starts at policy entry and includes estimation. Setup
includes initialization. The reply path includes serialization,
transport and receiver validation. Feedback and the worker availability
notice occur after validation. The age columns start at the scheduled
release. Medians of the parts need not add to the median of the whole.

| Arm | To send | Send to worker | Build | Convert | Setup | Solve | Check | Policy return to validation | Validated age | Available age |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 0.477 | 0.233 | 1.838 | 0.197 | 0.632 | 0.420 | 0.044 | 0.288 | 4.372 | 4.849 |
| B | 0.503 | 0.235 | 1.846 | 0.196 | 0.631 | 0.420 | 0.044 | 0.290 | 4.485 | 4.967 |
| C | 0.503 | 0.235 | 1.845 | 0.196 | 0.630 | 0.420 | 0.044 | 0.295 | 4.472 | 4.968 |
| D | 0.490 | 0.234 | 1.827 | 0.196 | 0.210 | 1.144 | 0.046 | 0.286 | 4.687 | 5.179 |

The following medians use only the 25 retry jobs. B refreshes q on
the existing workspace. C converts the same matrices to the dense PIQP
form during retry setup. Neither policy receives another period.

| Arm | Setup | Solve | Check | Extra elapsed | Validated age | Available age | Latest validation | Latest availability |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B | 0.021 | 1.089 | 0.019 | 1.141 | 6.528 | 6.687 | 8.989 | 9.155 |
| C | 0.245 | 0.771 | 0.041 | 1.129 | 7.534 | 7.743 | 9.046 | 9.259 |

The primary check ended at ages 4.39–7.64 ms on these jobs. None
approached the 16 ms entry cutoff. The [clock probes](FOLLOWUP.md#clock-probes)
exercise the gates separately. The original 20 ms deadline governs
receiver validation. Selected commands enter the simulated drive on
the next interval.

## Seven unresolved stops

These are the last three opportunities in each interrupted run.
A late reply arrived after the receiver deadline. An expired job
was already out of time when the dispatcher took it. A driver miss
was too late to enter the queue.

| Block | Arm | First | Second | Third |
| ---: | --- | --- | --- | --- |
| 6 | A | 77 late | 78 expired | 79 driver |
| 6 | B | 174 late | 175 driver | 176 late |
| 6 | C | 347 late | 348 late | 349 expired |
| 7 | A | 23 late | 24 expired | 25 late |
| 7 | B | 63 late | 64 driver | 65 expired |
| 7 | C | 109 late | 110 driver | 111 driver |
| 7 | D | 129 late | 130 driver | 131 driver |

All seven occurred in the last two blocks. Balancing arm position
cannot pair host load or identify what happened on the host. The
two measured falls were separate evaluated violations. The
[controlled loss experiment](FOLLOWUP.md) examines those histories.
