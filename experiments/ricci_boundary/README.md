# Which observation can still save a Ricci control cycle?

15 December 2026 · G1 tray simulation · Local Python receiver

**A worker occupied for more than 41 ms still met the next usable
command's deadline.** In two matched comparisons the immediate
dispatcher stopped after 232 intervals. Keeping one observation pending
let the robot finish setdown, withdraw both palms and return for
inspection. Both runs used the same 20 ms deadline and refusal limit.

There is a second result. The receiver can discard a late command
while the worker retains the calculation. In one exposed case, what
the worker remembered changed a later physical outcome in simulation.

[Measured design](PLAN.md) · [How the receiver works](DESIGN.md)
· [Memory diagnosis](CARRY.md) · [Advance information](INFORMATION.md)
· [Records](evidence) · [Reproduce](#reproduce)

## One job can miss without making the next job late

Protect the planned starts at 226 and 228 by omitting work at 225
and 227. Start a slow job at 229. A pre-reply wait holds its result
until at least 41 ms from release. The driver keeps integrating at
ten 2 ms substeps per control period. The prior command is applied
one period after selection. Each fallback uses the previous admitted
torque and current observed velocity.

| Event | Immediate | One pending observation |
| --- | --- | --- |
| 228 | Accepted | Accepted |
| 229 | Late | Late |
| 230 | Worker busy | Original deadline expired before start |
| 231 | Worker busy at release | Started after release, validated on time |
| 232 | Run ended | Command from 231 applied |
| End | Three refusals | Inspection complete |

Availability was measured after the worker checked the receiver's
acknowledgment. At 230 the original 20 ms budget had already expired
when the worker became available. At 231 only the first 1–2 ms of
a new budget had passed. Pending dispatch could still use the rest.

| Added work | 229 ready, immediate | 229 ready, pending | 231 validated, pending |
| --- | ---: | ---: | ---: |
| None | 41.396 ms | 41.490 ms | 5.327 ms |
| One archive verifier | 41.397 ms | 41.374 ms | 4.997 ms |

Each cell measures elapsed time since **that job's nominal release**.
Both pairs shared controller inputs, earlier starts, commands and
motion through the incoming state at 229. The pending method discards
expired inputs and never extends a deadline. The [previous result](../ricci_timing/README.md)
at 40 ms depended on requiring availability exactly at release.

## What survived the controls?

We used the same new sensor draw, 3785845827, throughout the primary
panel. The transmitted forecast reserves 226 and 228 in pattern B.
Pattern A moves the first reservation to 225. Every other started
job in the six-release window receives a minimum forward delay, except
in the clear control. Both sides of each comparison use the same
controller, including the existing guard. A completion requires
the [entire service](../../src/nisayon/engine/contact_rules.py).

| Fixed forecast B | B at 30 ms | B at 41 ms | Unexpected A at 41 ms | Clear |
| --- | ---: | ---: | ---: | ---: |
| Immediate | 0/2 | 0/2 | 0/2 | 2/2 |
| Pending | 2/2 | 0/2 | 0/2 | 2/2 |
| Protect reservations | 2/2 | 0/2 | 0/2 | 2/2 |
| Protect with pending | 2/2 | 2/2 | 0/2 | 2/2 |
| Omit all predicted late jobs | 2/2 | 1/2 | 0/2 | 2/2 |

Each denominator pairs one run without added work and one with an
extra process verifying a retained archive in memory. The table covers
40 of the 44 attempts. Four more attempts test the original timer and
correct advance information. All ten clear cases finished. Protecting
the reservations omitted two updates in each clear case. Omitting
every predicted miss cost four.

**No dispatch strategy won the full comparison.** The simple omission
rule tied protection with pending under the added load. Its other
B41 run diverged before the intervention. All started jobs validated
on time in that run. Job 38 validated in 15.715 ms. The worker sent
its availability in 19.706 ms, but the receiver observed it at
29.950 ms. That cost start 39. The guard later stopped the run after
456 intervals. Counting it as evidence against an omission at 225
would attribute a pre-existing difference to the wrong decision.

**The original timer finished both times.** At a 30 ms minimum the
original worker wait returned to observed availability at 35.453
and 34.925 ms for job 229. The staged wait reduced those times to
30.350 and 30.310 ms. All four runs finished. Faster return alone
earned no recovery in this comparison.

**Accurate information helped within the matched comparison.**
Telling the omission rule that A was coming yielded two completions.
Both wrong B forecasts stopped after 228 intervals. The plan also
required a matched B control on both loads. The early divergence at
39 broke one match, so the full information criterion failed.

### Cost and replication

The [primary index](evidence/index.json) binds 44 attempts, 25 full
completions and 19 interruptions. All 24,774 observed intervals
replayed from reset under recorded starts and eligibility, including
every interruption. There were 24,671 starts, 72 deliberate omissions,
22 busy releases and nine expirations. Forty-seven started jobs
validated late. Integration overran three edges. Every fallback was
prepared before its edge.

The acquisition took 548.56 s. Driver and worker process CPU summed
to 154.36 and 119.86 s respectively. The 22 loaded attempts added
272.39 CPU seconds and 2,751,291 archive checks. The extra process
used 0.989–0.997 CPU seconds per second of its measured lifetime.
The host was shared. No particular scheduling delay can be attributed
to competing work. The task and wait patterns were deliberately
selected. Pooling these attempts as a reliability estimate would
be misleading.

## Does the controller keep an update that the receiver rejects?

In A41, trials 28 and 29 intentionally left out calls 226 and 229.
Trials 32 and 33 computed both and discarded their replies. All four
used the same fallback rule at 226, 227, 229 and 230. Their applied
commands matched until a different timely reply at 228 reached the
simulator at 229. The first sensor difference followed at 230.

The [offline experiment](CARRY.md) independently varied the retained
state at 226 and 229. The primal warm start is the solution vector
used to initialize the next OSQP solve. Other state includes the
filter, hypothesis bank and remaining worker memory. The receiver
used the same four fallback positions throughout. Each cell gives the
number of integrated intervals for **one** recomputed trajectory.

| Retained at 226 ↓ / 229 → | None | Warm start only | Other state only | Full update |
| --- | ---: | ---: | ---: | ---: |
| None | 800 | 800 | 800 | 800 |
| Warm start only | 800 | 800 | 800 | 800 |
| Other state only | 800 | 800 | 800 | 800 |
| Full update | 800 | 800 | 800 | **330** |

The diagonal endpoints reproduced both corresponding measured histories
at each load. All sixteen paths matched a separate execution from
reset. Only keeping both complete updates reproduced the interruption.
Calls 327–329 arrived on time. Each solver status was `solved`, but
the normalized residuals were 2.089, 2.877 and 2.767 against a limit
of one. The existing checks rejected all three.

The [diagnostic archive](evidence/carry.json.gz) covers 12,330
simulated intervals. Acquisition took 56.38 s using two offline
processes. This is a factorial check on one exposed seed. There is
no basis here for always undoing a late computation, or for blaming
the estimator alone. The controller would need a tested rule for
which state to retain after a missed deadline.

## How much does the dispatcher need to know?

Consider all fifteen placements of two fast jobs in a six-job
window starting with an available worker and a cleared guard. Suppose
a slow job occupies the worker for **more than 40 and at most 45 ms**
from release. A fast job needs **at most 15 ms** from the later
of release and availability. Grant acceptance of timely results
for the scheduling calculation. The simulated controller can still veto.

For pattern A, omitting 225 forces three refusals. For B, starting
225 forces three refusals even with a queue. Before the choice, a
dispatcher receiving no distinguishing signal has the same history
in both cases. If it starts with probability p, its chance of success
is at most p on A and at most 1 − p on B. Even a randomized dispatcher
cannot ensure more than one half on the worse of these two patterns
under those assumptions.

[Enumerating the full family](advice.py) gives six individually viable
pairs. The [separate clock check](certificate.py) tried all 64
start subsets per pair and dispatch mode. It found six surviving
start patterns under immediate dispatch and 22 under pending dispatch.
Only six of the fifteen pairs had a survivor in either case.

| Start rule | Minimum distinct messages | Fixed bits | Worst-case chance of surviving the window without a message |
| --- | ---: | ---: | ---: |
| Immediate | 6 | 3 | 1/6 |
| Pending | 4 | 2 | 1/4 |

The minimum follows from matching lower and upper bounds. In the
immediate model all six pairs are mutually incompatible. With pending,
the four pairs formed by choosing one of 226 or 227 and one of 228
or 229 are mutually incompatible. No causal strategy can cover two
members of such a set. Randomly choosing a strategy gives at most
the reciprocal of the set size on the worst member. Choosing uniformly
among the following covering policies attains it in the model.

| Pending symbol | Possible fast jobs | Decisions |
| --- | --- | --- |
| 0 | 226 and 228 | Submit that pair |
| 1 | 226 and 229 | Submit that pair |
| 2 | 227 and 229 | Submit that pair |
| 3 | (225, 228), (227, 228) or (227, 230) | Start 225. A timely reply leaves 228. After a miss, try 227 and 228. If 228 misses, try 230. |

This is a single fixed-width message before 225. The fourth policy
can learn from an actual reply. At 45 ms of occupancy and 15 ms of
following service it has **zero slack** in two cases. Adding one
nanosecond to either bound breaks the witness on those two paths.
The bound excludes advance side channels, preemption, extra workers
and a different guard. The experiment provides the message. Predicting
it from real observations remains open.

### Running the message policies

We fixed [the physical comparison in simulation](MESSAGES.md) before
drawing a second common sensor seed, 4097732583. An experimental
sender selected a symbol. The dispatcher's [decoder](messages.py)
saw that symbol and the past availability of replies. Only after
its choice did the transport assign the actual hold. We compared the
two complete mechanisms, changing both information and dispatch.

| Fast releases | Six messages, immediate | Four messages, pending | Matched incoming history |
| --- | ---: | ---: | --- |
| 225, 228 | 800 | 800 | Yes |
| 226, 228 | 348 | 348 | Yes |
| 226, 229 | 800 | 800 | Yes |
| 227, 228 | 800 | 800 | Yes |
| 227, 229 | 800 | 800 | No |
| 227, 230 | 800 | 800 | Yes |

**Both methods finished five of six. The full criterion failed.**
The same six-call schedule can remain feasible while the controller
rejects later actions. Every assigned service bound held for the
started jobs in the window and the first ordinary job at 231. The
smallest observed margin was 3.337 ms. The two stopped runs had
identical motion and no late validations. Calls 345–347 were timely
vetoes. On the primary draw, trial 18 had the same opportunities
through 348 and finished. For the 227/229 pair a late validation at
100 changed one history before 225. Both completions remain in the
table. They cannot establish a matched effect.

In the six-release windows the immediate rule started 12 calls and
omitted 24. Pending started 15 and omitted 21. The extra three
starts were probes with results that arrived late. Combined driver
and worker CPU was 48.14 s for immediate and 47.57 s for pending.
The [12 attempts](evidence/messages/index.json) took 189.23 s
altogether. They do not establish a CPU saving, task gain, or
ability to obtain reliable advice on a device.

### What to test next

After a rejected late result, can we retain the sensor update and
restore just the previous primal vector? Compare that executable
feedback path with the unchanged controller on fresh draws. Charge
the exchange that tells the worker whether its reply was admitted.
Include a case in which discarding the new vector hurts. Check the
whole task and preserve the missed starts. The diagnostic study
motivates that test without selecting an implementation.

## Reproduce

Run from the checkout root using Python 3.12 and the [Brain 01 lock](../ricci_brain01/uv.lock).
No runtime dependency was added. The first group of commands checks
the finite bound and retained records without loading the simulator.

```sh
export PYTHONPATH="$PWD/src:$PWD/experiments/ricci_brain01"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
M=experiments.ricci_boundary
for check in bounds advice certificate review carry message_review
do
  .venv/bin/python -m "$M.$check" || exit 1
done
```

Use the numerical environment to rerun all started jobs and recompute
the plant at each step. The readers deliberately withhold positive
replay-dependent decisions when called without `--replay`.

```sh
(cd experiments/ricci_brain01 && uv sync --frozen --python 3.12)
P="$PWD/experiments/ricci_brain01/.venv/bin/python"
for check in review carry message_review
do
  "$P" -m "$M.$check" --replay || exit 1
done
"$P" -m pytest --import-mode=importlib -o addopts='' -q \
  experiments/ricci_boundary experiments/ricci_timing experiments/ricci_research \
  experiments/ricci_brain01/tests experiments/ricci_brain02/tests
```

[The retained identities](pins.py) bind the three studies separately.
`review --full` exposes every attempt, including starts, CPU costs,
omissions and measured availability. Numerical results may differ
on another platform. Byte checks depend on a trusted source identity.

### New local measurements

The following commands create new directories and never overwrite
earlier attempts. Use a host where one extra CPU process is acceptable.
The primary and message panels draw new seeds. Carry uses the published
primary panel. The message panel checks the published prior identity.
New acquisitions do not replace those references automatically.

```sh
out=$(mktemp -d)
"$P" -m "$M.run" "$out/panel"
"$P" -m "$M.carry" --acquire "$out/diagnosis"
"$P" -m "$M.messages" "$out/messages"
```

For new panels, pass a directory and separately trusted index digest
to the corresponding reader with `--directory` and `--sha256`.
Preserve incomplete starts and failures. This is a local experiment
adapter. No changes were made to the original session contract,
the controller's deployment defaults or the physical acquisition gate.

### Verification on 15 December

All 44 primary and 12 message histories matched native replay across
33,470 timed control intervals. The 16 offline memory interventions
replayed separately. The Ricci command above passed 212 software tests,
including 30 in this study. The [247 selected base tests](../ricci_research/README.md#verification-on-15-december-2026)
passed in the separate repository environment. The public documentation
and engineering register checks found no new errors. These checks do
not qualify device timing or establish a population effect.
