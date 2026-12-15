# Can a new installation reach the evidence?

The earlier catalog exposed 60 entries. A user looking for Ricci, Panda,
LongWAM or the N117 measurement decision got no result. The installed
qualification engine already handled a much wider range of questions.

The 0.3.0rc11 source candidate keeps every previous entry name. It adds
a short menu, filterable [Python and command discovery](../../CAPABILITIES.md)
and three calculations that run in a fresh directory. Read the
[comparison](checks.json) for the exact wheel digests, entry classes,
query results and installation checks.

## Three questions to try

| Command | Calculation | Limit |
| --- | --- | --- |
| `nisayon study lift` | Score 80 heights on each side of 120 simulated pairs. The final count was 109 against a minimum of 108. The early count fell from 108 to 101 against a minimum of 102. Reject the change. | Only the exposed `normalization-1` comparison. No new resets. |
| `nisayon study hold` | Recompute continuous error bounds for a missing first reading. Both 30 and 55 are possible peaks. The limit is 30, so the outcome is unresolved. | Constructed contract and observations. No calibration claim. |
| `nisayon study ricci` | Recount completed services from ten matched simulated blocks. With measured timing, five arms completed 7, 9, 8, 9 and 9. Eight stops remained unresolved. All 50 controlled services completed. | Retains the study's original selection. No solver, motion or clock replay. |

Use `--json` or `nisayon.review.study(name)` for the evidence digest, scope,
details and separate deployment status. Exit 0 means the calculation
completed. Unknown names and unavailable or corrupted study bytes return
exit 2. The wheel supplies both the inputs and their pins. Checking them
detects a changed file but confers no independent custody.

The [input checks](../../../tests/test_sdk_catalog.py) compare every Lift
line with [the development archive](../verification-2026-12-15/README.md)
in recorded inspection order. The [hold capture](../hold-2026-12-15/capture.json)
and [Ricci report](../../../experiments/ricci_state/evidence/report.json)
are byte copies. The wheel grew by 222,833 bytes. Including only the two
Lift arms keeps the simulator, model weights and unrelated assignments
out of the installation.

## Coverage and remaining gaps

The 393 entries comprise 107 commands, 91 Python names, 22 readers,
14 examples, 3 offline studies, 153 source guides and 3 web destinations.
Several entries describe different ways to use the same code. The counts
measure discoverability. They do not count independent capabilities.

The [source index](../../../src/nisayon/review/reports.json) points at
[the reviewed revision](https://github.com/manfromnowhere143/nisayon/tree/686be291b049aebd8e3d7442063022fdf67ce820).
It covers each immediate study README under `experiments`, `docs/reviews`,
`docs/experiments/results` and `docs/evaluation/results` there, plus thirteen
cross-project and contribution guides. These links are historical. Later source
changes require a new reviewed snapshot. The web links open the live site.
Thing is a design study. Ricci's research API uses a separate source
environment. Local contact execution needs the locked native profile.

An installed reader can identify a packet it cannot reassess. Both
interpreters reproduced the [83 earlier outcomes](../sdk-discovery-2026-12-14/README.md#reproduce-the-compatibility-check).
22 supported review, 33 required source, 16 had an assessment mismatch
and 12 had a checker identity mismatch. The new catalog preserves those
refusals. Use the matching implementation when reviewing old records.

## Engineering choice

We compared the old command list with filtered discovery on the same
queries. The comparison counts matching records and checks destinations.
The queries were chosen during development. This is no estimate of how
long an independent engineer would take to complete a task.

[Python's parser](https://docs.python.org/3.12/library/argparse.html#sub-commands)
already supplies the qualification commands. Static metadata describes
the studies and optional environments. [Click's lazy command model](https://click.palletsprojects.com/en/stable/complex/#lazily-loading-subcommands)
can defer imports. It would still need separate checks for optional
commands and source-only results. A [packaging entry point](https://packaging.python.org/en/latest/specifications/entry-points/)
can locate a dispatcher, but does not establish whether a reader can
recompute a result. Installation diagnostics now check each dispatcher
target and refuse duplicate bindings. The [CLI guidelines](https://clig.dev/#output)
informed the separate human and JSON formats. We kept the existing parser,
dependencies and seven-field JSON projection. No command, plugin or packet
code runs as a result of searching.

## Reproduce

From a clean checkout with uv 0.11.28, use a new directory for each run.

```sh
ROOT="$PWD"
OUT="$(mktemp -d)"
uv build --wheel --out-dir "$OUT/dist"
uv export --frozen --no-header --no-dev --no-emit-project -o "$OUT/runtime.txt" >/dev/null
uv run --frozen pytest -q tests/test_sdk_catalog.py tests/test_packet_review.py
cd "$OUT"
for version in 3.12 3.13
do
  uv venv --python "$version" "env-$version"
  py="$OUT/env-$version/bin/python"
  uv pip install --python "$py" -r runtime.txt dist/*.whl
  "$py" -I "$ROOT/docs/reviews/sdk-catalog-2026-12-15/probe.py"
  "$py" -I "$ROOT/scripts/verify_installed_sdk.py" --wheel dist/*.whl --out "proof-$version"
  "$py" -I "$ROOT/docs/reviews/sdk-discovery-2026-12-14/replay.py" "$ROOT"
done
```

The two base installations each matched 208 wheel files and passed 19
workflow calls, including rejection, input refusal and unresolved outcomes.
Separately, [the installed probe](probe.py) invokes the 103 help commands
under the installed Python or installed console scripts. It also opened local
documentation for all 91 Python names and listed laboratory capabilities
on both interpreters. Eight source commands using uv are outside this check.
Help checks establish entry point resolution only.
No hardware, private mission files or reserved outcomes are required.
