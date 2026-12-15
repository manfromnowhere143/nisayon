# Can Ricci finish two obligations on one worker?

15 December 2026 · N123 · Design before enrollment

The first comparison distinguished CPU work from a wait. A late reply
was only one way to lose a turn. A timely reply can keep the worker busy
after validation. This experiment asks what happens when the worker has a
second obligation that can yield between files.

I introduced a competing task, a single SHA-256 check of each of the
44 dispatch, 12 message and 50 state archives from N121 and N122.
The 106 compressed histories total 79,188,712 bytes. They are immutable
and independent of the current command. Checking these archives is an
experimental load. No evidence attributes the original stalls to it.

## Three schedules

Keep a single process for the controller and one outstanding exchange.
Use the existing pending dispatcher, digest receipt and numerical state.
Preload the same files in the worker on every run, including ordinary
runs. Clock the load. When a check arrives, start at the first serviced
tick at or beyond that release, after checking the primary reply's
acknowledgement and before reporting availability. The checker cannot
defer any part of validation or change the command. Use identical order,
bytes, pinned digests and one SHA-256 calculation per file in each arm.

- **Batch** checks the entire archive before freeing the worker.
- **Fixed** yields every eight files. Fourteen served jobs suffice.
- **Budget** checks at least one file and yields after a file if the job
  is at least 14 ms old. This reserves a nominal 6 ms for the remaining
  exchange and variation. A file in progress can exceed that budget.

Set a separate 320 ms deadline for the check from its nominal release,
including dispatch delay. This gives the fixed alternative two extra
periods. The deadline is an assigned workload parameter. No OS bound
follows from the margin. Count an unfinished archive as incomplete.
Preserve every interruption, including those before the check arrives.
Do not count the check as complete on a missing arrival.

## Enrollment

First run all three schedules on exposed N122 block 0 with a single
request at 299. Proceed to confirmation only if the native replay and
work-accounting checks pass and at least one sliced schedule completes
both obligations. No development run contributes to confirmation.

Then draw six new sensor seeds, excluding earlier draws. Pair each reset
across all three arms with the following order. Each arm occupies each
position twice. Ordinary cases have no verification request.

| Block | Sole friction | Request | Order |
| --- | ---: | ---: | --- |
| 0 | 0.60 | Ordinary | batch, fixed, budget |
| 1 | 0.65 | 680 | fixed, budget, batch |
| 2 | 0.60 | 299 | budget, batch, fixed |
| 3 | 0.65 | 299 | batch, budget, fixed |
| 4 | 0.60 | 680 | budget, fixed, batch |
| 5 | 0.65 | Ordinary | fixed, batch, budget |

## Decision

Score task and archive separately. Full success requires the original
20 ms controller contract, setdown, withdrawal and inspection, and when
requested, all 106 checks in time. Preserve the original refusal and
violation rules. Recompute the entire plant, sensors, estimator, supervisor
and torque history for every real calendar. Any mismatch invalidates the
panel. Charge actual host variation, CPU, startup and retention. Measure
matched prefixes before each request and report any differences.

For either sliced rule to merit another test, require at least two paired
gains in full success and at least two gains in completed robot tasks
against batch, no paired loss in either score, both ordinary tasks
complete, no violation and no missed archive deadline in its own four
requested trials. Also require that at least two of the task wins have
identical physical and command histories through the incoming request.
Prefer fixed on a tie. Advance budget over a qualifying fixed rule only
if it adds at least one full success with no losses and no task loss.
If fixed fails, budget must still avoid losses to fixed on either score.
Report pair counts and changes on omitting any block. An interrupted
motion remains unresolved. This is a finite comparison on one host.
Keep controller defaults and physical qualification unchanged.
