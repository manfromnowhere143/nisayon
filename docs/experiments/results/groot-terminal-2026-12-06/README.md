# Preserve the episode behind the reported outcome

6 December 2026. GR00T's quota-corrected evaluator can count an invalid success
or report reset metadata as terminal progress. This investigation reproduces
the boundary through actual Gymnasium vector environments and supplies a
[small amendment with regressions](candidate-with-tests.patch) on
[PR #819](https://github.com/NVIDIA/Isaac-GR00T/pull/819), revision
`f44f5a2422d730a2dea59bda9dda081b847d9e2f`.
AUTHENSOR owns the quota correction and already identified the validity
limitation. This work adds native reproduction, reset-success and missing-field
cases, and a tested correction. It does not claim discovery of the known issue
or duplicate either quota PR.

The amendment and reproduction were [delivered on the existing PR](https://github.com/NVIDIA/Isaac-GR00T/pull/819#issuecomment-7460914370)
and read back exactly. The [delivery receipt](delivery.json) binds the tested
head, public packet and comment. Adoption and maintainer acceptance are pending.

The relevant contract is episode identity: success, validity, progress, score,
length and reward must describe the completed episode. With Gymnasium 0.29.1's
inline reset, terminal metadata moves into `final_info`; top-level metadata
describes the next reset. With 1.2.2's default next-step reset, a later call can
return reset metadata without executing an action. The collector previously
combined these sources. See Farama's [autoreset specification](https://farama.org/Vector-Autoreset-Mode).

```mermaid
flowchart LR
    A["Completed episode<br/>success · validity · progress"] --> B["Vector reset boundary"]
    R["Next episode's reset metadata"] --> B
    B --> C["Select this worker's step metadata<br/>honor presence masks"]
    C --> D{"Actual environment steps?"}
    D -->|yes| E["Accumulate this episode<br/>count only valid terminal records"]
    D -->|no| F["Reset only<br/>do not add outcome evidence"]
```

## Native observations

| Check | Unchanged #819, Gymnasium 0.29.1 | Unchanged #819, Gymnasium 1.2.2 | Amendment |
| --- | --- | --- | --- |
| Seven development cases | 0 pass, 7 fail | 4 pass, 3 fail | 7 pass on each version |
| Four changed-condition confirmation cases | 0 pass, 4 fail | 0 pass, 4 fail | 4 pass on each version |
| Final relevant suite, including new cases | Not used as a baseline aggregate | Not used as a baseline aggregate | 39 pass, 1 skip on each version |

The author's existing 14 tests pass unchanged in the initial 0.29.1 run. They
exercise scripted vector responses; the new tests use actual `SyncVectorEnv`
and spawned `_RobustAsyncVectorEnv` workers, native `MultiStepWrapper`, the full
rollout entry point and its final validity filter. Only the controlled task and
stateless policy are supplied by the test. GR00T imports run normally; no model
weights, import stubs or extracted collector are used.

The first failure replaces an invalid successful episode with the reset's
`valid=True`, consuming the quota before the subsequent valid failure. Other
cases report reset progress `-1` instead of terminal progress, promote failed
episodes when reset metadata contains success, or raise on a masked `None`
entry while another worker continues. The reset-success fixtures deliberately
make the two sources disagree; they do not estimate how often a robot reset
actually reports success.

The correction selects one source for all relevant metadata, respects per-worker
presence masks, and ignores reset-only calls identified by the native wrapper's
step count. The additional confirmation cases change lengths, values and action
chunks to two and three actions. Their oracle checks the complete outcome tuple,
including reward and actual inner-step count. Both original-source reversions
fail all four cases. These are constructed controls, not statistical estimates
of benchmark bias.

## Evidence and reproduction

[Results and command receipts](results.json), [decision register](decisions.json),
[initial freeze](freeze.json), [final source binding](final-source.json) and the
[test adapter](test_terminal_info.py) retain the comparison. Full upstream
pre-commit passes. One relevant test skips because
`ci.metrics.utils._sim_eval_defaults` is unavailable in the public checkout;
the skip is not counted as a pass.

The first confirmation used a frozen source digest. The upstream lint hook later
restored its import order; the [exact difference](post-freeze-import-order.patch)
is retained. Final source and patch-form tests were rerun after that change.
Those later checks reuse the exposed cases. Two earlier test setup failures
caused by an omitted `tests` import path are retained separately from evaluator
failures. Command time excludes research, environment preparation and review;
no complete-cost or owner-efficiency advantage is claimed.

In a clean checkout of the exact upstream revision with its compatible Python
3.12 test dependencies installed, apply `candidate-with-tests.patch`, then run:

```sh
PYTHONPATH="$PWD:$PWD/tests" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
python -m pytest tests/gr00t/eval/test_rollout_terminal_info.py \
  tests/gr00t/eval/test_rollout_episode_quota.py \
  tests/gr00t/eval/test_rollout_episode_length.py \
  tests/gr00t/eval/test_rollout_max_episode_steps.py \
  tests/gr00t/eval/sim/wrapper/test_multistep_aggregate.py -q
```

Run the command in separate compatible environments for Gymnasium 0.29.1 and
1.2.2. The local executions used isolated Gymnasium overlays over an unchanged
existing Python 3.12.13 environment: NumPy 1.26.4, torch 2.9.0, transformers
4.57.3, pytest 8.3.5, macOS 14.4 arm64. These are reproduction constraints, not
a recommendation to install the entire upstream GPU stack on macOS.

## Remaining limits

This verifies the default vector modes used by the pinned rollout entry point.
Explicit 1.2.2 same-step mode, alternate vector implementations, inconsistent
optional terminal fields, stateful policy resets and the wrapper's separate
truncation semantics are not qualified. The step-count contract is required.
Actual LIBERO/RoboCasa tasks, learned policies, CUDA, Linux and physical robots
were not executed. There is no corrected published robot success rate, measured
model-quality gain, independent evaluation or owner-cost result. Upstream
adoption and maintainer acceptance remain separate from these local checks.
