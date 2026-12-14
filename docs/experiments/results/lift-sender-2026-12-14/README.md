# What one reading could decide on the next lifts

I trained a sender on one panel of simulated Panda lifts and froze
its rule before the next. It recovered one of the two lifts missed
by always sending. It kept every shared completion on schedule and
used 67 fewer updates. **I rejected it.** The second missed lift was
also required.

That failure has two explanations at different levels. At the exact
input, the rule chose the wrong setting. With uncertainty on that
input, no rule using the same five settings could preserve every
requirement. Two pairs of resets let a reader check the limit by
subtraction.

## Before looking at B

I kept the [earlier 32 resets](../lift-threshold-2026-12-14/ORDER.md)
exposed. The [original design](DESIGN.md) preceded both new panels.
Each panel had 32 assigned resets. I used A only for development of
the two fitted rules. It also tested the earlier published rule.
I added [equal-budget controls](CHALLENGE.md) after A, before B.
The controls rerun B. The unit is a reset throughout.

| Public record | What it fixes |
| --- | --- |
| [Design](https://github.com/manfromnowhere143/nisayon/commit/4274e9e1bded6f2682838210ef18bfa45721a9d1) | Task, input, decisions, fitting and assignments |
| [A enrollment](https://github.com/manfromnowhere143/nisayon/commit/2a8e93b0e2d5f74a4fa6fec7ee7b04a85522e29a) | First 32 after checking 631 consumed assignments |
| [A evidence](A.nisayon.zip) | 224 trajectories and the original declaration |
| [B enrollment](https://github.com/manfromnowhere143/nisayon/commit/bdb92c8dee2ccde29e6f4cf2eb5b9c92b70168f2) | [Rule](B/rule.json), [seeds](B/seeds.json), [controls](B/budget.json) and [hashes](B/lock.json) |
| [B evidence](B.nisayon.zip) | 288 trajectories from the frozen comparison |

These commits were local before each acquisition. I reported the B
digests before execution. The runner refused altered copies of the
rule, seeds, enrollment, control assignment and lock. This provides
a record of what I ran. It cannot establish independent custody.

The unchanged policy runs on every step. A sender can hold the last
issued vector for one step. I required every lift to reach the
external height criterion by call 60, with no more calls and no
more updates than always sending on that reset. Total updates must
decrease. Both arms missing a lift still violates the task. The input
to the selector is a copy of the first component of the first
normalized command. The fitted rule minimizes worst-case violations
on A, then maximizes savings on conforming resets. [Method and
arithmetic checks](METHOD.md).

## Which obligations survived?

The tables count updates at the interface. Later means more calls
when both policies complete. Lost and gained count completion
discordances relative to always sending. The last column counts a
reset with multiple breaches once.

**A, development**

| Sender | Lifted / 32 | Calls | Sends | Lost | Gained | Later | Extra sends¹ | Violations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Always | 31 | 1,367 | 1,367 | 0 | 0 | 0 | 0 | 1 |
| 0 | 31 | 1,367 | 1,367 | 0 | 0 | 0 | 0 | 1 |
| 0.023789… | 31 | 1,371 | 1,276 | 0 | 0 | 3 | 0 | 4 |
| 0.03125 | 31 | 1,374 | 1,219 | 0 | 0 | 4 | 0 | 5 |
| 0.046452… | 30 | 1,390 | 1,095 | 1 | 0 | 6 | 1 | 8 |
| Alternating | 30 | 1,392 | 705 | 1 | 0 | 14 | 0 | 16 |
| Published | 31 | 1,368 | 1,362 | 0 | 0 | 1 | 0 | 2 |

**B, frozen test**

| Sender | Lifted / 32 | Calls | Sends | Lost | Gained | Later | Extra sends¹ | Violations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Always | 30 | 1,439 | 1,439 | 0 | 0 | 0 | 0 | 2 |
| 0 | 30 | 1,439 | 1,439 | 0 | 0 | 0 | 0 | 2 |
| 0.023789… | 30 | 1,436 | 1,326 | 0 | 0 | 0 | 0 | 2 |
| 0.03125 | 29 | 1,443 | 1,282 | 1 | 0 | 3 | 1 | 6 |
| 0.046452… | 29 | 1,444 | 1,142 | 1 | 0 | 5 | 0 | 8 |
| Alternating | 32 | 1,403 | 709 | 0 | 2 | 14 | 0 | 14 |
| Published | 30 | 1,438 | 1,423 | 0 | 0 | 0 | 0 | 2 |
| Nearest | 31 | 1,414 | 926 | 1 | 2 | 8 | 0 | 9 |
| Robust | 31 | 1,417 | 1,372 | 0 | 1 | 0 | 0 | 1 |

¹ Resets using more updates than their paired reference.

The published rule on A lost no lift relative to the reference but
finished one later. Every menu choice missed reset 2269469146.
Even revealing the reset identity would not repair that menu.
On B, alternation finished all lifts but delayed 14. The nearest
rule and the robust rule each finished 31. Only one avoided a
loss relative to the reference. Counting completed lifts alone
would conceal the difference.

### Which rule looked better on A?

I calculated this comparison after B to separate fit from transfer.
Each entry gives **violating resets / sends saved on conforming resets**.
Each panel contains 32 resets. Failed rows earn no savings here.
The exact numbers above include all actual sends.

| Rule fitted on A | A exact | B exact | A bounded | B bounded |
| --- | ---: | ---: | ---: | ---: |
| Nearest | 1 / 450 | 9 / 367 | 20 / 39 | 18 / 64 |
| Robust | 1 / 69 | 1 / 67 | 1 / 50 | 4 / 17 |

Judged only at the exact readings on A, nearest saved more at the
same violation count. On B it violated eight more resets than the
robust rule. Bounded error also exposed a weakness in the robust
rule. The best achievable violation count on B at that error was one.

For A I selected from the complete direct trajectories already
acquired for fitting. No fitted selector ran live on A. For B I also
ran both selectors from reset. This comparison describes one change
of panel. It cannot estimate the optimism of selecting the best of
many noisy evaluations, a separate question studied in the
[Agentic Robotics selection experiment](https://arxiv.org/html/2608.07555v1).

To recompute all eight entries from the root, use the same installed
reader as for the main report.

```sh
python - <<'PY'
from fractions import Fraction
from pathlib import Path
from nisayon.engine import lift_panels as p
root = Path("docs/experiments/results/lift-sender-2026-12-14")
parent = "2dad5fbda42f008f2be0a55df031bb1c4dad015a9449b42918d770d738afef09"
leaf = "ba85fdcc504ab7ff1e9325cc78e104d1ee9808a85874c6a82055057139e723be"
p.review(root, expected_sha256=leaf)
_, a, _ = p.training(root, parent)
rules = p.fit(a)
_, b, _ = p.assess(p.load(root/"B.nisayon.zip", leaf)[0], "B", parent, rules)
for name in ("nearest", "robust"):
    for table in (a, b):
        for error in (Fraction(0), p.ERROR):
            result = p.evaluate(table, rules[name], error)
            print(name, "A" if table is a else "B", error, len(result.violations), result.saving)
PY
```

## A direct check without optimization

![The two exact breakpoints and the result at the declared error](pairs.svg)

Consider only the original five thresholds and B. For a reset with
first coordinate x, the selector can receive any real reading
within e of x, including the endpoints. A deterministic choice
affects only the threshold. Each threshold was run from reset and
each exact selector path matched its chosen direct run. The true
command and subsequent control loop receive no injected error.

| Reset | First coordinate | Always | Intermediate | Alternate |
| --- | ---: | ---: | ---: | ---: |
| 889020946 | 2234733/4194304 | miss | miss | 47 |
| 4136167763 | 140945/262144 | 43 | 43 | 44 |
| 3559005783 | 14800391/33554432 | miss | miss | 38 |
| 2422835264 | 2103893/4194304 | 43 | 43 | 44 |

Numbers are policy calls to completion. Both misses require
alternation among the five settings. The other two rows forbid it.
A pair can report the same reading as soon as e reaches half the
gap. At equality the shared midpoint belongs to both closed intervals.

| Absolute error in normalized units | Least possible number of violating resets on B |
| --- | ---: |
| Below 20387/8388608 | 0 |
| From 20387/8388608 to below 2030753/67108864 | 1 |
| At least 2030753/67108864 | 2 |

**Lower bound.** Each overlapping pair requires a violation. The
pairs share no reset. Their midpoints are 4489853/8388608 and
31631535/67108864.

**Attainment.** The intermediate threshold works on every reset
except the two requiring alternation. The reader checks all the
other rows to establish that the two partners shown are the nearest
resets forbidding it. For each required alternation whose interval
touches no forbidden interval, alternate throughout that interval.
Choose intermediate everywhere else. This loses at most the number
of conflicting pairs. The same argument would need revisiting if
the two conflicts shared a reset or required different actions.

This constructs a rule **after** observing B, just for this menu
and this copy model. It proves the count of violations, without
optimizing savings. The [reader](../../../../src/nisayon/engine/lift_budget.py)
checks both steps against the whole table. The measured opportunity
to reduce sends is separate from the inference about violations.

The frozen rule chose zero on 889020946. With exact input it missed
one reset where the exposed table permits zero misses. At the
declared radius 12526887/536870912 it risks four distinct violations,
three more than at the exact reading. The best possible count there
is one. The signed savings range from **16 to 126 updates** across
all possible copies, including nonconforming runs. These endpoints
sum paired extremes for independently variable errors. This is a
finite range, with no confidence level or measured noise model.

The [earlier bound](../lift-threshold-2026-12-14/ORDER.md) concerned
other resets and a wider set of settings. The difference in bounds
cannot be attributed to a single cause.

## The equal-budget result went against the fitted rule

The [quota packet](quota.nisayon.zip) runs three periodic masks, five
fixed event triggers and the frozen robust choice. Send on call one of
each four, then hold once among the next three. A periodic sender
omits a fixed position. Each trigger takes the first eligible hold,
or holds at four. The selector only chooses the trigger threshold.
A 60-call run has 45 sends. Earlier completion ends the trajectory,
so the counts below differ. They include every miss.

| Sender | Lifted / 32 | Calls | Sends | Lost | Gained | Later | Extra sends¹ | Violations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Omit 2 | 31 | 1,398 | 1,045 | 0 | 1 | 11 | 0 | 12 |
| Omit 3 | 30 | 1,453 | 1,092 | 0 | 0 | 17 | 0 | 19 |
| Omit 4 | 31 | 1,428 | 1,081 | 0 | 1 | 14 | 0 | 15 |
| 0 | 31 | 1,428 | 1,081 | 0 | 1 | 14 | 0 | 15 |
| 0.023789… | 31 | 1,437 | 1,088 | 0 | 1 | 12 | 0 | 13 |
| 0.03125 | 32 | 1,408 | 1,067 | 0 | 2 | 10 | 0 | 10 |
| 0.046452… | 31 | 1,440 | 1,090 | 0 | 1 | 15 | 0 | 16 |
| 2 | 31 | 1,398 | 1,045 | 0 | 1 | 11 | 0 | 12 |
| Robust | 31 | 1,430 | 1,082 | 0 | 1 | 14 | 0 | 15 |

The best fixed event trigger finished every lift but was late on
ten. The best periodic schedule violated twelve resets. The fitted
rule violated fifteen. At threshold 2, the event trigger reduces to
omitting the second call. Equal outcomes there are a control. The
original and constrained sender families have different semantics.
No arm passed. There is no advantage for the fitted choice.

## Checks, work and scope

The complete acquisition comprises 224 development trajectories,
288 frozen test trajectories and 288 paired quota trajectories.
They used 9,629, 12,873 and 12,820 policy calls respectively. A
command update counts a new vector at the interface. The recurrent
policy still ran and the simulator still stepped on each hold.

The [ordinary mixed integer calculation](../../../../examples/qualification/lift_threshold/panel_milp.py)
agreed on violations and savings at all 90 [A checks](A/comparison.json)
and 63 [B checks](B/comparison.json). Each panel has 497 candidate
radii including zero. Those checks cover the edges of the reported
constant regions. The direct proof above independently explains the
minimum count on B. This is agreement between methods on my data.

[STEP, sections III–IV](https://arxiv.org/html/2503.10966v1) and
[N-SCORE, section III](https://arxiv.org/pdf/2603.13616#page=4)
study obtaining evidence of distributional differences between
policies. This experiment enumerates every assigned reset and tests
per-reset requirements. It claims no reduction in evaluation trials.
The simulations establish neither a population failure probability
nor a physical reliability bound. No traffic, hardware, operator
effort or net owner saving was measured.

### How much could 32 resets establish?

The rule missed one of 32 assigned resets at the exact input. As a
sensitivity calculation only, suppose a fixed rule instead faced
32 independent, identically distributed Bernoulli trials for the
event of any violation. Inverting a [one-sided exact binomial
test](https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbino.htm)
at 95% gives the upper endpoint by solving
`(1-p)^32 + 32 p (1-p)^31 = 0.05`, about 13.985%. Even with zero
failures the endpoint would be `1 - 0.05^(1/32)`, about 8.937%.
Neither number is a reliability bound for these simulations or a
physical system. The seed schedule supplies no such sampling premise.

## Review

Use the source candidate built from [this revision](https://github.com/manfromnowhere143/nisayon/tree/f7ab7d75023f19677f21801ca9dec463133f80a5).
From the root of the current source use the following command.

```sh
D=docs/experiments/results/lift-sender-2026-12-14
uv run --frozen python -m nisayon.engine.lift_budget "$D" --sha256 5bf6c1d78babac96ebbe6fa35fd96d719a97c9cffc172d2e419c47c9071e964e
```

The reader checks all three archives and rebuilds both rules from A.
The assessment includes assignment order, paired differences, conflicts
and timing charges. Success of this command establishes agreement with
the evidence. The deployment decision remains unresolved.

## Reproduce the checks

I used CPython 3.12.13 on arm64 macOS 14.4. The Lift process used
MuJoCo 3.2.7, robosuite 1.4.1, robomimic 0.3.0, PyTorch 2.5.1
on CPU and NumPy 1.26.4. The model SHA-256 was
`3ee222cab41f78ba27afca7ef6f70f9f21bd3cc0a37bd79c0b2351dbede51605`.
No physical sensor or robot was involved. The recipient trusts the
capture of heights, state stamps, identities, costs and complete
enrollment. The hashes identify the records. They cannot establish
that the simulator describes a particular physical system.

| Wave | Episodes | Phase elapsed s | Process CPU s | Setup within phase s |
| --- | ---: | ---: | ---: | ---: |
| A | 224 | 138.574 | 169.247 | 3.221 |
| B | 288 | 173.637 | 216.598 | 3.221 |
| B quota | 288 | 176.536 | 219.503 | 2.589 |

The phases include resets and all assignments. The outer process
also verifies inputs. Its observed durations were 139.60, 176.36
and 178.65 seconds. Do not add the phase and process measurements.
The per-method costs in the packets include reset charges. I reused
a cached model and simulation environment. I did not measure the
full initial acquisition, development effort, environment preparation
or owner costs.

I also solved the full finite comparison for [panel A](A/all-radii.json)
and [panel B](B/all-radii.json).
The comparison uses direct trajectories before consulting the saved
frontier. It found the same 53 and 39 constant regions, including
savings and exact changes, at all 497 candidate radii in each panel.
SciPy 1.13.1 took 7.082 and 5.785 seconds for these solves. This
comparison uses the same observations. It measures no reduction in
acquisition or evaluation work.

To check the outer edges with the simulation environment, set
`P` to its Python executable. Use [the pinned setup](../../../../examples/qualification/lift_threshold/README.md)
for the model if needed. No model or simulator is needed for the
ordinary solver itself.

```sh
M=examples.qualification.lift_threshold
"$P" -m "$M.panel_milp" "$D/A.nisayon.zip" --sha256 2dad5fbda42f008f2be0a55df031bb1c4dad015a9449b42918d770d738afef09
"$P" -m "$M.panel_milp" "$D/B.nisayon.zip" --sha256 ba85fdcc504ab7ff1e9325cc78e104d1ee9808a85874c6a82055057139e723be
```

For the full sweep, run this from the root for both archives.

```sh
"$P" - "$D" <<'PY'
from pathlib import Path
import json, sys, zipfile
from examples.qualification.lift_threshold import panel_milp as m
for name in ("A", "B"):
    folder = Path(sys.argv[1])
    with zipfile.ZipFile(folder / (name + ".nisayon.zip")) as z:
        data = {k:z.read(k) for k in z.namelist() if k.startswith("evidence/")}
        x, base, costs = m.table(data)
        radii = sorted({abs(a - b)/2 for a in x for b in x})
        answers = [m.solve(x, base, costs, r) for r in radii]
        changes = [v for i,v in enumerate(answers) if i == 0 or
                   any(v[k] != answers[i-1][k] for k in ("violations","saving"))]
        assert changes == json.loads(z.read("assessment.json"))["diagnostic"]["frontier"]
        assert answers == json.loads((folder/name/"all-radii.json").read_text())["answers"]
        print(name, len(answers), len(changes))
PY
```

### Installation and packet identity

I built the 0.3.0rc4 source candidate locally. The hosted v0.2.0
prerelease predates these readers. The [installation checks](installed.json)
cover 183 installed files and 14 SDK and CLI calls in each of two
clean environments, CPython 3.12.13 and 3.13.14. Both also reproduced
the earlier Lift conflict report. The three archives alone are
sufficient inputs to the installed budget reader. A recipient does
not need the producer, a solver or simulator packages.

| Artifact | SHA-256 |
| --- | --- |
| `nisayon_workspace-0.3.0rc4-py3-none-any.whl` (780,637 bytes) | `3713280d470a02448c1ce8b3b860c72f423bb96ac2633358e0829b66259de4cc` |
| Exported runtime requirements | `7bf929847e2e62cae8f12f7017db70c6e1867e01481c5820fc7763d28390535a` |
| [A](A.nisayon.zip) | `2dad5fbda42f008f2be0a55df031bb1c4dad015a9449b42918d770d738afef09` |
| [B](B.nisayon.zip) | `ba85fdcc504ab7ff1e9325cc78e104d1ee9808a85874c6a82055057139e723be` |
| [Quota](quota.nisayon.zip) | `5bf6c1d78babac96ebbe6fa35fd96d719a97c9cffc172d2e419c47c9071e964e` |
| Complete review JSON including the final newline | `95178f6be23034420902be44f3831a2eeee5c9a0c833f37f885b502911bcc2e4` |

From the source root, build and compare the two digests before
installing. The same commands work with the second tested Python.

```sh
T=$(mktemp -d)
D=docs/experiments/results/lift-sender-2026-12-14
uv build --wheel --out-dir "$T/dist"
uv export --no-header --frozen --no-dev --no-emit-project --format requirements-txt --output-file "$T/runtime.txt" >/dev/null
W="$T/dist/nisayon_workspace-0.3.0rc4-py3-none-any.whl"
openssl dgst -sha256 "$W" "$T/runtime.txt"
```

```sh
uv venv --python 3.12 "$T/env"
P="$T/env/bin/python"
uv pip sync --python "$P" --require-hashes "$T/runtime.txt"
uv pip install --python "$P" --no-deps "$W"
uv pip check --python "$P"
mkdir "$T/evidence"
cp "$D/"*.nisayon.zip "$T/evidence/"
cd "$T"
H=5bf6c1d78babac96ebbe6fa35fd96d719a97c9cffc172d2e419c47c9071e964e
"$P" -I -m nisayon.engine.lift_budget evidence --sha256 "$H" > review.json
openssl dgst -sha256 review.json
"$P" -m zipfile -e "$W" unpacked
PYTHONPATH="$T/unpacked" "$P" -S -m nisayon.engine.lift_budget evidence --sha256 "$H" > bare.json
cmp review.json bare.json
```

The installed reader reproduced the full comparison in 3.182 s on
3.12 and 2.609 s on 3.13 in one local invocation each. These single
observations include process startup. Other jobs shared the host.
The timing difference provides no version comparison.

The original prospective execution used [the A freeze](https://github.com/manfromnowhere143/nisayon/tree/2a8e93b0e2d5f74a4fa6fec7ee7b04a85522e29a)
and [the B freeze](https://github.com/manfromnowhere143/nisayon/tree/bdb92c8dee2ccde29e6f4cf2eb5b9c92b70168f2).
After each enrollment and before the corresponding native wave I
committed the assigned file and consumed-condition ledger. The B
runner verifies the separate lock. This is the acquisition record,
with paths abbreviated. The ledger has already consumed these
conditions. Do not rerun enrollment to present a repetition as fresh.

```sh
"$P" -m "$M.panels" run A "$R/A" --assets "$ASSETS"
"$P" -m "$M.panels" export A "$R/A" --out "$D/A.nisayon.zip"
H=338f0300b8ad72f50bf8c14f6bda66bae266cf88605420fde0db9ad82aebaba9
"$P" -m "$M.panels" run B "$R/B" --assets "$ASSETS" --lock-sha256 "$H"
"$P" -m "$M.locked" controls --folder "$R/budget" --assets "$ASSETS" --sha256 "$H"
"$P" -m "$M.panels" export B "$R/B" --out "$D/B.nisayon.zip"
"$P" -m "$M.export_budget" "$R/budget" "$D" --parent-sha256 ba85fdcc504ab7ff1e9325cc78e104d1ee9808a85874c6a82055057139e723be
```

### Failures outside the assigned trials

I kept seven additional exposed setup episodes separate from the 800
assigned runs. The first comparison called the wrong helper after
two episodes. I checked those records directly before the remaining
two and exercised three quota paths separately. The comparison code
was ready before the B assignments ran.

The first A export included a local writer lock that the archive
format refuses. I recovered the original evidence through the
existing transfer collector, checking the empty lock and a second
read. The first quota export used the wrong archive directory for
the parent digest. The recipient refused it. Moving that entry
under `evidence/` preserved all trial and assessment bytes. Neither
repair required another trajectory. A unit fixture with empty
receipt directories also failed. It now includes receipts.

The first broad suite exposed a gap in the older assignment audit.
Its search missed both nested panels. I made it reconcile relative
paths recursively and tested duplicate assignments. A separate
check binds each of the 64 new assignments to an observed control
and the corresponding archive. The original condition ledger and
the validation requirements were preserved.

I changed the parent, policy, a command, membership by omission and
addition, the claimed advantage and one boundary in seven separate
copies. I rebuilt each index and supplied its new archive digest.
The recipient refused all seven. See [the recorded reasons](installed.json).
This checks internal consistency and the pinned assessment premises.
It cannot detect an entirely unreported experiment.
