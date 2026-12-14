# Rechecking a campaign without scoring every earlier trial again

14 December 2026 · [Decision before implementation](DECISION.md) · [Library use](../../../../examples/qualification/succession/README.md#reuse-a-verified-history) · [Measurements](study/index.json) · [Local checks](verification.json)

The [earlier comparison](../succession-2026-12-13/README.md#fixed-stream-and-separate-live-run)
left a practical problem. A conventional script took 0.585 s. My persistent
writer took 4.893 s and reached the same decisions. How much of the difference
came from verifying the same history over and over?

I kept the durable writer, the root speed limit, all assignments and the
portable reviewer. I changed how a running process verifies earlier work.
**Median time fell from 4.922 s to 2.310 s** across six orders of three
methods. The session used about 6.2 MiB more peak memory at the median.
All 18 runs reproduced every trajectory digest and decision in the earlier
fixed sequence, including the deliberately missing measurement.

## Check the result

From this source checkout, with Python 3.12.13 and uv 0.11.28, run

```sh
uv run --frozen python examples/qualification/succession/review_prefix.py
```

The [reviewer](../../../../examples/qualification/succession/review_prefix.py)
pins the index to `edb63e1f9eb3169064784ab9cecdc7ca0f395d650f926bc9ad5e4fc367b1c8e9`.
It checks all 18 original ZIPs inside the [compressed transport](study/archives.tar.xz).
For each it verifies the external campaign and checkpoint, replays the
receipt chain, and applies the original [separate calculation](../../../../examples/qualification/succession/reference.py)
to the 500-step traces. It compares the actions, observations, metrics,
failures and results against the [fixed reference](../succession-2026-12-13/study/fixed.json).
The [expected output](summary.json) has 1,134 attempts and 18 missing final
positions. Only the writer source changes in the historical bindings.

Each campaign restores the baseline, admits gains 140 and 150, rejects
160 on peak speed, rejects the underdamped 180 on speed and overshoot,
withholds 152 with a missing position at −44 mm/s and confirms the admitted
150 controller. The original speed allowance remains 140 mm/s. The two
eligible improvements survived. No harmful candidate advanced in the four
decidable proposals. The missing case remains outside those error counts.

All conditions had been exposed. Every assignment ran again in closed loop.
The final panel tests the mechanics of confirmation on this repeated sequence.
It supplies no fresh statistical evidence. The 18 repeats are timing
observations on one Mac, with no inference to other systems or physical tasks.

## Which work changed

The [driver](../../../../examples/qualification/succession/benchmark_prefix.py)
runs one process per method per block, in all six permutations. The plain
path replays the whole store. A new session per call can reuse work between
the initial check and the decision inside `resume`. One session for all
calls can also reuse the work between stages. All three execute 63 trials,
read the store 22 times and perform full archive verification.

| Per run, median of six | Plain path | Session per call | Session per campaign |
|---|---:|---:|---:|
| Elapsed, creation through review | 4.922 s | 4.099 s | 2.310 s |
| CPU over the same interval | 6.230 s | 5.440 s | 3.653 s |
| Creation | 0.029 s | 0.032 s | 0.038 s |
| Enrollment across seven stages | 1.001 s | 1.017 s | 0.131 s |
| Execution and committed checks | 2.960 s | 2.095 s | 1.209 s |
| Reset inside execution | 0.079 s | 0.076 s | 0.077 s |
| Export and internal verification | 0.618 s | 0.620 s | 0.615 s |
| Separate archive review | 0.307 s | 0.308 s | 0.308 s |
| Setup after imports, outside timed work | 0.110 s | 0.107 s | 0.122 s |
| Whole worker including launch and setup | 5.171 s | 4.340 s | 2.572 s |
| Peak resident memory through review | 110.2 MiB | 107.4 MiB | 116.3 MiB |
| Trajectory checks including repeats | 882 | 693 | 315 |

Rows overlap. Medians need not add. CPU includes threads. The timed
interval starts after imports and one runtime binding. The outer interval
includes process launch, final comparison and worker exit. Packing all
68,324,760 ZIP bytes for publication took another 17.695 s once, outside
the workers. The full comparison command took 90.766 s. One untimed
session preflight preceded it. Human effort, model charges and total
owner cost are unmeasured.

A session across calls won each paired comparison. Ratios of plain time
to session time ranged from 2.070 to 2.178. The 53.1% reduction in medians
cleared the predeclared 25% threshold. Reuse within one call saved 16.7%,
below that threshold. The earlier conventional script still has the
shorter recorded time and lacks these transaction guarantees. Its measurement
belongs to the previous experiment.

The worker counts entries into the simulator, receipt loader and metric
function with [CPython local monitoring](https://docs.python.org/3.12/library/sys.monitoring.html#sys.monitoring.set_local_events).
Of the 315 session checks, 63 score new results during execution, 63 check
the committed results, 126 check the store and ZIP during export and 63
review the published ZIP. The plain writer spends another 567 checks on
already verified trajectories. Counters, timings, execution and capture
depend on the producer. The reader recomputes verdicts and arithmetic.
It cannot reconstruct clocks or establish simulator truth from a ZIP.

## Two valid endings

I added a separate recovery control after the timing experiment. In a
four-stage campaign I killed a worker after 125 simulation steps. The
waiting session kept its prior trial, charged the lost attempt and ran
one complete retry. After five of six trials of the next proposal, I
copied the stopped store. I executed the last assignment in each copy,
withholding only its final position in one. Both stores then ran final
confirmation on the same earlier controller. This deliberately duplicates
reservations for a negative control. Never treat the copies as independent
evidence.

| Recorded history | Receipts | Attempts | Proposal | Final confirmation | Checkpoint prefix |
|---|---:|---:|---|---|---|
| [Complete](fork/complete.nisayon.zip) | 59 | 25 | Rejected | Supported | `c3318dbb` |
| [Position withheld](fork/masked.nisayon.zip) | 59 | 25 | Unresolved | Supported | `210220b4` |

The [two histories](fork/control.json) have the same campaign, accepted
parent, controller and final verdict. They share 18 attempts. In total I
started 32 attempts, of which 31 completed. The waiting session read the
replacement on disk. Its previous checkpoint failed inspection, retry
and enrollment. Each archive rejected the other checkpoint. An older pin
shared by both histories cannot distinguish their later events.

```sh
uv run --frozen python examples/qualification/succession/challenge_history.py \
  docs/experiments/results/verified-prefix-2026-12-14/fork \
  --sha256 2e9873f5ba85569a3fbfdebd68870f064a8ec3e39c24137bdec5b2608f5f7796
```

The [reader](../../../../examples/qualification/succession/challenge_history.py) checks the common prefix,
both histories, the single changed measurement, the charged retry and
crossed checkpoints. See the [output](fork/summary.json). A process signal
and the instant it was delivered are producer observations. This exercise
tests local process death. Power loss and uncooperative writers remain outside scope.

## Every committed boundary

I also rebuilt the [interrupted original](../succession-2026-12-13/study/live.nisayon.zip)
one receipt at a time. The [143 reports](prefixes.json) matched fresh replay
byte for byte, including pending and rejected states. Summed inspection
times were 21.335 s for cold replay and 0.950 s for the session. This is
a growing series of inspections, separate from the 18 timed campaigns.

Changing an earlier simulator warning preserved every file name, size,
modification time and the final receipt. Both readers rejected it. Restoring
the original bytes restored the report. Removing later receipts gave a
valid earlier state. Both readers refused that state when given the later
checkpoint. Retain the latest trusted checkpoint separately. No local
reader can reveal an entirely hidden campaign.

The [session tests](../../../../tests/engine/test_succession_session.py)
also cover malformed suffixes, mutable return values, root changes,
process transfer and kills on either side of publishing a promotion.
The [writer tests](../../../../tests/engine/test_succession.py)
exercise competing writers, spent observations and changed runtime bindings.

## What survives a writer change

I used the evaluator from the [previous public revision](https://github.com/manfromnowhere143/nisayon/commit/9f5e0a9c0ae96efae10408178fcbbad2333e5e27)
with the new review scripts. It reproduced both summaries exactly, including
all 18 timed archives and both alternative histories. In the other direction,
I [rebuilt the earlier store](installed/compatibility.py.txt) from a copy of
its 143 numbered records. The new version read the old result and exported
the original ZIP byte for byte.

I also stopped after record 0041, with a valid enrollment awaiting execution.
The current writer refused to run that stage through either a plain path or a
session. The writer source was the only changed binding. Returning to the
original code on the complete copy reproduced an exact historical retry
with zero further trials. An existing store needs its bound writer for
continuation. The [execution record](verification.json) includes both checks.

## Repeat the checks

Use new output paths. The timed reproduction requires the original native
bindings including platform, library hashes and Python version. It refuses
a different setup. The portable reviewer needs neither MuJoCo nor the
writer. To run a new example on another supported setup use the
[CPU walkthrough](../../../../examples/qualification/succession/README.md#execute-on-cpu).

```sh
uv run --frozen python examples/qualification/succession/audit_prefix.py
uv run --frozen --group native python examples/qualification/succession/benchmark_prefix.py artifacts/session-comparison
uv run --frozen --group native python examples/qualification/succession/challenge_history.py artifacts/history-control --execute
```

Pass each new folder and its own printed `--sha256` value to the respective
reader. The [plan](study/plan.json) records order and source hashes. The
[execution record](verification.json) separates process receipts, test
results and the installed check. The [installed smoke](installed/smoke.py.txt)
ran three stages outside Git with a pause and a new handle in each stage.
The [ZIP](installed/installed.nisayon.zip) and [checkpoint](installed/receipt.json)
remain available. A second installation without the producer modules
or simulator checked it and both studies.

This is an opt-in local optimization. The session retains the complete
earlier byte sequence in memory and reads it from storage at every open.
It assumes the same deterministic reader in a trusted process. A restart
discards that work. The [architecture](../../../ARCHITECTURE.md#what-a-session-can-reuse)
explains the fallback. No software SDK verdict, historical archive, release
tag or protected evaluator changed.
