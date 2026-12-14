# Development

Hosted checks currently run only through manual dispatch, following the operator's
10 November instruction to stop automatic Actions runs. Pushes and pull requests
do not trigger them. Use the local checks below; a missing hosted result is not
a passing result. Restore automatic triggers only when hosted execution is available
and the operator resumes it.

The repository contains workspace tools, bounded experiment engines, the native
qualification SDK and a browser instrument. The first joint case and two development comparisons are implemented
and measured. Neither comparison demonstrates an efficiency advantage; the
reserved screen remains unrun. See the [release scope](RELEASE.md).

The [temporal software harness](experiments/TEMPORAL_INTERFACE.md) adds local
queue/lifecycle execution, durable event prefixes and a separate reference
assessment. It needs only the base environment. Its constructed software cases
and historical source extraction stay separate from robot-policy confirmation.

## Local setup

The [native qualification SDK and CLI](NATIVE_QUALIFICATION.md) execute bounded
software checks in an explicit owner project, including outside Git. Use
`nisayon-qualify` for that interface; workspace commands below retain their
repository identity checks. The qualification adapter needs no simulator in
the SDK host and preserves the owner's existing dependency environment.

Install Git, Python 3.12, uv and ripgrep (`rg`) before the Python environment.
Workspace search calls ripgrep directly. Use `brew install ripgrep` on macOS
or `sudo apt-get install ripgrep` on Debian/Ubuntu. CI installs this system
prerequisite explicitly and reports its version; Python dependencies use the
committed lockfile. Base CI checks do not install the optional simulator stack.

Use a new checkout for these installation commands. Do not synchronize either
environment retained by an experiment protocol.

```sh
uv sync --frozen
make check-base
uv run nisayon doctor
```

`doctor` also checks local client configuration. A public source checkout omits
those private settings, so it reports them as missing until local client setup
is configured. That result is separate from `make check` and does not mean the
base package or retained-score reproduction failed.

Python is pinned in `.python-version`; direct and transitive dependencies are
locked in `uv.lock`. The development group includes NumPy, h5py and psutil for
record, array and resource-monitor tests. The workspace package still declares
only the MCP SDK as a direct dependency. Its tools need no database, cloud account or
API key.

Simulation and policy dependencies are an optional locked extra. In a separate
checkout with a new environment, install and check the full stack with:

```sh
uv sync --frozen --extra simulation
UV_NO_SYNC=1 make check
```

`UV_NO_SYNC=1` runs the checks against the completed full installation without
resynchronizing it. Run the preceding frozen sync first.
Tests that require PyTorch or robomimic report skips in the base profile and run
when those packages are installed. Tests that need private retained artifacts
also report skips when those artifacts are absent; a clean checkout is not a
scientific replay. Use `PYTEST_ADDOPTS=-ra` to see the skip reasons.

Native measurement and execution tests have a smaller locked profile:

```sh
make check-native
```

The manual CI candidate has a separate Linux/macOS native job. Local execution
uses `artifacts/venv-native` and requires the contact tests as well as native recorder tests;
a missing native dependency fails that job. Base checks retain parameter, identity,
capability and missing-runtime refusal coverage while skipping only the 14
contact cases that execute MuJoCo. This profile selects MuJoCo 3.3.2
with the development group's NumPy 1.26.4. It conflicts with the historical
`simulation` extra, whose MuJoCo 3.2.7 pin remains unchanged; use separate
environments. These tests do not install LIBERO, execute a learned policy, or
reproduce the retained camera experiments.

The retained environments' exact package and file identities belong to the
historical protocols. The [joint CPU Lift case](experiments/LIFT_PROTOCOL_V3.md)
and [historical clean reproduction](experiments/CLEAN_REPRODUCTION.md) retain
their original reproduction instructions.

The [Lift transfer evidence reader](experiments/TRANSFER_EVIDENCE.md) uses only
the `records` extra. Its installed CLI can inspect a relocated raw B2 packet
outside Git. Use a separate environment for that recipe; do not synchronize
either retained experiment environment. It does not execute a policy or simulator.

### Inspect a retained processor packet

The installed base package can read an existing bounded processor store without
a Nisayon workspace or the numeric/robot dependencies used to produce it:

```sh
nisayon external-decision inspect /absolute/path/to/processor-store
```

This checks the existing processor-case format; it is not an importer for any
checkpoint or robot log. `verified_complete_store` requires all assignments and
a verified summary, manifest and seal. An unsealed valid prefix remains
`verified_prefix`, even with all assignment records present. Partial finalization
is invalid. Neither integrity state grants scientific acceptance.

Inspection never executes or retries assignments. Exit 0 means inspection
succeeded and can include an incomplete prefix; consumers must read `integrity`
and the scoped summary. Invalid stores return 1; invocation/output errors return
2. Optional `--out` must be outside the raw store and refuses an existing file.
`external-decision run` still requires a Nisayon workspace and its execution
dependencies.

The [N020 probe](experiments/results/n020-system-review-2026-10-11/readback.json)
retains the original failure and corrected readback. In the execution worktree,
repeat its software controls against copies of the existing exposed store:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B scripts/experiments/probe_processor_readback.py \
  --store artifacts/external-decision-001/workflows/nisayon-b-v1 \
  --out artifacts/processor-readback-reproduction
```

Choose a new output directory. The probe preserves every input file and blocks
numeric/robot execution imports during its CLI check outside Git.

`uv run python scripts/install_local.py` installs four symlinks in
`~/.local/bin`: `nisayon`, `nisayon-mcp`, `nisayoncodes`, and `nisayonclaudes`.
It adds scoped project trust for both clients, local approval for Nisayon's MCP
server and full-access launch mode, and Nisayon routing notes to the clients'
global instruction files. Claude trust changes only this root's entry in
`~/.claude.json`; authentication and other projects are preserved. Originals and a change
manifest go to a private dated directory under `~/.local/share/nisayon/setup`.
The script refuses to overwrite an unrelated command with the same name.

On another machine, add `~/.local/bin` to the shell PATH if needed. The launcher
resolves its repository from the installed script, so the checkout can live at
a different path. Moving it requires reinstalling the symlinks deliberately.

The local launcher preserves paths relative to the caller for
`nisayon review`, `qualify`, `verify-lift-transfer` and `external-decision inspect`.
These commands and `discover` use the selected interpreter in isolated
mode. Workspace operations and MCP still start in the selected root.
Use absolute paths for scripts that previously depended on a change of
directory.

## Instrument checks

The frontend is included in current source with its lockfile and retained public
fixtures. From `apps/instrument`, run `npm ci`, then `npm run check` using the
pinned CI Node version. The manual workflow configures Python `make check` and frontend checks on both
Linux and macOS. Its native MuJoCo controls use the separate locked native group.
These hosted jobs did not execute in the current reconciliation.
See the [application guide](../apps/instrument/README.md) for local preview and
for the difference between recorded evidence and cinematic imagery.

## Launch and resume

```sh
nisayoncodes
nisayoncodes resume --last
nisayonclaudes
nisayonclaudes --continue
```

Both launchers enter the canonical checkout. Use `--workspace /path/to/worktree`
to select a worktree belonging to the same Git repository. `--print-config`
prints the exact argument vector and working directory without starting a model.
Ordinary client arguments pass through without shell evaluation.

Codex starts with `--dangerously-bypass-approvals-and-sandbox`,
`--dangerously-bypass-hook-trust`, and web search enabled. Claude starts with
`--dangerously-skip-permissions --permission-mode bypassPermissions`,
`--model fable --effort max`. Explicit Claude model or effort arguments override
those defaults. Codex inherits model choice from the user's configuration.

These are the requested developer permissions. Provider policies and operating
system access remain applicable. Benchmarks require their own isolation from
reserved answers; these developer sessions are not that isolation boundary.

## One memory, two clients

`AGENTS.md` is the common working contract. `CLAUDE.md` imports it. Both clients'
startup hooks load the short handoff and recent checkpoints. MCP provides
on-demand access to the larger record.

| Store | Contents | Versioned |
|---|---|---|
| `docs/SESSION_HANDOFF.md` | Current objective, verified state, next action | Yes |
| `memory/notes/*.json` | Findings, decisions, constraints, preferences; source and status | Yes |
| `memory/checkpoints/*.json` | Progress, next action, unresolved questions and Git state | Yes |
| `work/queue.json` | Small ordered set of engineering tasks | Yes |
| `.nisayon/sessions/*.json` | Lifecycle event and mechanical Git snapshot | No |
| `.nisayon/runs/<id>/` | Command metadata, stdout and stderr | No |

Write a useful note when something changes what the next engineer should do:

```sh
nisayon memory add --kind finding --status observed \
  --title 'Reset contract requires queue clearing' \
  --body 'Example only: replace with the actual observation and its limits.' \
  --source path/to/retained/result.json

nisayon checkpoint --summary 'What changed and what was checked' \
  --next 'The next executable task' --open 'An unresolved question' \
  --reference docs/RESEARCH_PLAN.md
```

Do not run the illustrative note unchanged. Notes are author records, not
independent evidence. Correct them with `--supersedes RECORD_ID`; history remains
available with `memory search --include-superseded`.

Hooks record SessionStart, PreCompact, Stop and SessionEnd when the client emits
those events. They do not read transcripts, infer scientific findings, summarize
unfinished reasoning, or guarantee execution after a crash. Save a semantic
checkpoint before a major transition. Hook failures report diagnostics without
creating a stop/retry loop.

## MCP surface

The project configurations are `.mcp.json` for Claude and `.codex/config.toml`
for Codex. Both run `uv run --frozen --offline nisayon-mcp` over stdio from the
workspace. Bootstrap dependencies once with `uv sync --frozen`.

| Tools | Purpose |
|---|---|
| `project_context`, `project_map` | Start and navigate |
| `project_search`, `project_read` | Find and inspect bounded source/document excerpts |
| `memory_add`, `memory_search` | Append and recover shared notes |
| `checkpoint_save`, `checkpoint_list` | Carry work between sessions |
| `run_list`, `run_inspect` | Inspect recorded command attempts |
| `workspace_doctor` | Diagnose the local environment |

Resources: `nisayon://context` and `nisayon://architecture`. The SDK handles
protocol negotiation and schemas. The native terminal executes commands; the
MCP server does not add another arbitrary-command interface. Simulation,
confirmation and evaluation run through the Python modules documented in the
experiment reports; this MCP surface remains navigation and retained evidence.

## Record an execution

```sh
nisayon run --label unit-tests --timeout 120 -- uv run pytest
nisayon runs
nisayon runs RECORD_ID
```

Arguments are passed directly to the process. Shell syntax requires an explicit
shell command. Keep credentials out of arguments and logs. Records include the
Git state, exact arguments, host platform, elapsed wall time, exit status and log
digests. Local raw logs are ignored by Git. Retain selected research artifacts
deliberately when an experiment requires them.

Completion, nonzero exit, timeout, interruption and launch failure are distinct.
A hard process kill or machine failure can leave `running` in the last record;
inspect the recorded PID and logs before deciding what occurred. Never promote
it to completed by inference. Command records do not measure human effort,
external billing or experimental validity.

## Concurrent sessions

The [engagement monitor](ENGAGEMENTS.md) adds a read-only GitHub queue shared by
same-repository worktrees. `nisayon engagements status` exposes pending changes
and stale reads; `nisayon start` includes its summary. Its local schedule uses
no model calls and does not send replies. Branch-local research memory still
requires deliberate integration as described below.

The prepared first-case assignments are in [the parallel mission](PARALLEL_MISSION.md).
Codex uses `../nisayon-codex`; Fable 5 uses `../nisayon-fable5`. For sessions
already open in the canonical checkout, follow the prompt's explicit working
directory and CLI instructions. Existing MCP processes do not change their
root when a shell command changes directory. Do not rerun the global installer
from a lane worktree.

Share a checkout for reading. Use worktrees when sessions would edit overlapping
files, and agree on file ownership:

```sh
git worktree add ../nisayon-adapter -b adapter/first-backend
nisayoncodes --workspace ../nisayon-adapter
```

The launcher bootstraps a missing worktree environment from the lockfile. Memory
is versioned with that worktree, not instantly synchronized across branches.
Merge notes and checkpoints deliberately. Unique record files avoid write
collisions; they do not resolve conflicting scientific interpretations.

## Checks and changes

`make check` runs Ruff, formatting verification, tests, and documentation checks.

Native execution verification rejects duplicate JSON keys and non-finite numbers,
including exponent overflow such as `1e999`. Two conflicting invocation IDs cannot
be reduced silently to the last one. Each decoded invocation, frozen protocol,
attempt, run and compressed trace is checked against its manifest's bytes and
digest at consumption, after the initial manifest scan. The manifest itself is
decoded from the bytes whose digest was checked. Confirmation metadata uses the
same shared decoder. The sealed historical B2 profile keeps its decoder within
the single file identified by `verifier_sha256`.

The shared decoder also refuses a nonzero floating token that rounds to zero,
such as `1e-400`, before it can support a measured equality against zero. Literal
signed zeros and nonzero subnormals remain supported. Other finite tokens keep
Python's binary-float rounding; this is not decimal-exact arithmetic. The
separate B2 decoder retains its historical policy. Serialization and digests of
still-supported records are unchanged, but the qualification checker source
identity changes: review old check archives with their recorded checker.
The [underflow correction](experiments/results/source-refresh-2026-11-16/README.md)
retains the exposed before/after controls and precise scope.

The [record-boundary controls](../tests/engine/test_native_record_decoding.py)
exercise conflicting keys, non-finite metadata and changes between the manifest
scan and decoding. These are constructed software controls, separate from robot
outcomes. Verified bytes still do not establish authenticity or scientific acceptance.
The parser hooks follow the [Python JSON interface](https://docs.python.org/3.12/library/json.html#json.loads);
duplicate-name interoperability and numeric limits are discussed in
[RFC 8259](https://www.rfc-editor.org/rfc/rfc8259.html#section-4).
The [correction record](experiments/results/native-record-decoding-001/result.json)
retains the 15 before-failing rejection controls, full checks, unchanged native
and B2 readbacks, and the corrected readback-harness failure.

Pytest removes each passing test body's `tmp_path` after its fixture finishes.
Failed test bodies keep their temporary files under the configured retention
count; command records keep the complete output for every check. This avoids
accumulating many copies of retained execution stores during a full suite.
It is pytest's `failed` retention policy, not a promise to preserve every setup
or teardown failure's files. Use a fresh temporary root outside Git for a
specific run when ownership or resource measurements matter. Never point
`--basetemp` at existing evidence: pytest clears that directory before use.
Override with `-o tmp_path_retention_policy=all` only when those copies are needed
and their storage fits the task's budget.

The tests cover repository identity, path boundaries, append-only memory,
interrupted commands, hooks, installation, launcher routing, and a real MCP
stdio round trip. The GitHub workflow runs the same checks with pinned actions.
Execution tests also check captured versus consumed observations, recorded run
identity, condition reuse, full-rerun repair boundaries, budgets, costs and
recovery. Evaluation checks are owned by the evaluation lane. Tests of labelled
fixtures remain distinct from retained physical simulator runs.

Keep the current task in `work/queue.json`. Change the architecture when a real
implementation decision requires it. Record the reason and evidence once; avoid
duplicating it across a new family of handoffs.

The initial local setup selected no remote or license. The research release now
uses [Apache-2.0](../LICENSE), with the [licensing boundary](LICENSING.md) and
[source-snapshot publication procedure](RELEASE.md). Private development history
must remain local. Publish only the checked release branch and preserve its
third-party notices and external-asset boundary.

[Architecture](ARCHITECTURE.md) · [Current handoff](SESSION_HANDOFF.md)

## Current coverage and frozen sources

The dated 3 December decision register, literature cutoff and component inventory
are historical inputs. `component-inventory-current.json` adds current coverage
and binds all three dated files by digest. Changed components remain pending body
review; a source change still invalidates a bound verified review. Registration
is not qualification. New source paths must be inventoried explicitly.

Three captured experiment sources are excluded individually from formatting and
lint. `tests/test_frozen_source_bytes.py` checks their exact historical hashes.
Maintained rendering scripts and service code remain under the normal checks.

The instrument uses separate TypeScript programs: browser source receives only
browser declarations; Node tooling and tests additionally receive locked Node
declarations. Run `npm ci`, `npm run typecheck`, `npm test -- --maxWorkers=1` and
`npm run build` separately in `apps/instrument`. Node 20.18.3 remains the historical
reproduction environment. The maintained manual workflow uses Node 24.18.0 LTS;
its type checks, 761 browser tests and production build passed separately on
12 December 2026. Those local results do not establish hosted CI execution.
