"""Native GR00T collector over real vector envs and controlled episode identities.

Only the environment factory and stateless policy are supplied by the test.
GR00T imports, its multistep wrapper, vector workers and result filtering are real.
This does not measure learned-policy quality or physical robot performance.
"""

import json
from functools import partial

import gymnasium as gym
import numpy as np
import pytest
from gr00t.eval import rollout_policy
from gr00t.eval._horizon_contract import PolicyHorizonSpec
from gr00t.eval.sim.wrapper.multistep_wrapper import MultiStepWrapper


class EpisodeEnv(gym.Env):
    """A declared sequence of (length, success, valid, progress, q_score)."""

    def __init__(self, script, reset_success=False, reset_metadata=True):
        self.script = script
        self.reset_success = reset_success
        self.reset_metadata = reset_metadata
        self.observation_space = gym.spaces.Dict(
            {"state.identity": gym.spaces.Box(-1000, 1000, (2,), dtype=np.float32)}
        )
        self.action_space = gym.spaces.Dict(
            {"action": gym.spaces.Box(-1, 1, (1,), dtype=np.float32)}
        )
        self.episode = -1
        self.steps = 0
        self.total_steps = 0

    def _observation(self):
        return {"state.identity": np.array([self.episode, self.steps], dtype=np.float32)}

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self.episode += 1
        self.steps = 0
        info = {}
        if self.reset_metadata:
            info = {
                "success": self.reset_success,
                "valid": True,
                "task_progress": -1.0,
                "q_score": -100.0,
            }
        return self._observation(), info

    def step(self, action):
        self.steps += 1
        self.total_steps += 1
        if self.total_steps > 200:
            raise RuntimeError("Controlled fixture exhausted its execution budget")
        length, success, valid, progress, score = self.script[
            min(self.episode, len(self.script) - 1)
        ]
        done = self.steps >= length
        info = {
            "success": bool(success and done),
            "valid": valid,
            "task_progress": progress if done else 0.0,
            "q_score": score if done else 0.0,
        }
        return self._observation(), float(self.episode + 1), done, False, info


def make_env(scripts, reset_success, reset_metadata, action_steps, **kwargs):
    return MultiStepWrapper(
        EpisodeEnv(scripts[kwargs["env_idx"]], reset_success, reset_metadata),
        contract=PolicyHorizonSpec(action_steps, 1, (0,), (0,)),
        max_episode_steps=100,
    )


class ZeroPolicy:
    def __init__(self, action_steps):
        self.action_steps = action_steps

    def reset(self):
        pass

    def get_action(self, observations):
        count = len(observations["state.identity"])
        return {"action": np.zeros((count, self.action_steps, 1), dtype=np.float32)}, {}


def collect(monkeypatch, scripts, count, reset_success=False, reset_metadata=True, action_steps=1):
    monkeypatch.setattr(
        rollout_policy,
        "create_eval_env",
        partial(make_env, scripts, reset_success, reset_metadata, action_steps),
    )
    result = rollout_policy.run_rollout_gymnasium_policy(
        "controlled/terminal-info",
        ZeroPolicy(action_steps),
        rollout_policy.WrapperConfigs(
            rollout_policy.MultiStepConfig(PolicyHorizonSpec(action_steps, 1, (0,), (0,)))
        ),
        n_episodes=count,
        n_envs=len(scripts),
        seed=173,
    )
    _, successes, infos = result
    print(
        "NATIVE_RESULT "
        + json.dumps(
            {"gymnasium": gym.__version__, "successes": successes, "infos": infos},
            default=lambda value: value.item() if isinstance(value, np.generic) else value.tolist(),
        )
    )
    return successes, infos


@pytest.mark.parametrize("n_envs", [1, 2])
def test_invalid_terminal_success_does_not_consume_valid_quota(monkeypatch, n_envs):
    scripts = [[(2, True, False, 0.9, 90.0), (3, False, True, 0.3, 30.0)]]
    if n_envs == 2:
        scripts.append([(5, True, True, 0.8, 80.0)])
    successes, infos = collect(monkeypatch, scripts, n_envs)
    assert sorted(successes) == ([False] if n_envs == 1 else [False, True])
    assert sorted(infos["episode_lengths"]) == ([3] if n_envs == 1 else [3, 5])
    assert all(infos["valid"])


@pytest.mark.parametrize("n_envs", [1, 2])
def test_progress_and_score_belong_to_terminal_episode(monkeypatch, n_envs):
    scripts = [[(2 + i, False, True, 0.2 + i * 0.1, 20.0 + i * 10)] for i in range(n_envs)]
    successes, infos = collect(monkeypatch, scripts, n_envs)
    assert successes == [False] * n_envs
    assert sorted(infos["task_progress"]) == [0.2 + i * 0.1 for i in range(n_envs)]
    assert sorted(infos["q_score"]) == [20.0 + i * 10 for i in range(n_envs)]


@pytest.mark.parametrize("n_envs", [1, 2])
def test_reset_success_does_not_promote_a_failed_episode(monkeypatch, n_envs):
    scripts = [[(2, False, True, 0.1, 10.0), (3, False, True, 0.2, 20.0)]] * n_envs
    successes, _ = collect(monkeypatch, scripts, 2 * n_envs, reset_success=True)
    assert successes == [False] * (2 * n_envs)


def test_partial_worker_reset_does_not_read_masked_metadata(monkeypatch):
    scripts = [
        [(2, True, False, 0.9, 90.0), (3, False, True, 0.3, 30.0)],
        [(7, True, True, 0.8, 80.0)],
    ]
    successes, infos = collect(monkeypatch, scripts, 2, reset_metadata=False)
    assert sorted(successes) == [False, True]
    assert sorted(infos["task_progress"]) == [0.3, 0.8]


@pytest.mark.parametrize("n_envs", [1, 2])
@pytest.mark.parametrize("action_steps", [2, 3])
def test_confirmation_preserves_complete_terminal_record(monkeypatch, n_envs, action_steps):
    """Changed lengths, terminal values and chunk boundaries after the source fix."""
    scripts = [[(4, True, False, 0.91, 99.0), (7, False, True, 0.37, 17.5)]]
    expected = [(False, 7, 2.0 * ((7 + action_steps - 1) // action_steps), 0.37, 17.5)]
    if n_envs == 2:
        scripts.append([(9, True, True, 0.83, 31.25)])
        expected.append((True, 9, float((9 + action_steps - 1) // action_steps), 0.83, 31.25))
    successes, infos = collect(
        monkeypatch, scripts, n_envs, reset_success=True, action_steps=action_steps
    )
    actual = list(
        zip(
            successes,
            infos["episode_lengths"],
            infos["episode_rewards"],
            infos["task_progress"],
            infos["q_score"],
            strict=True,
        )
    )
    assert sorted(actual) == sorted(expected)
    assert all(infos["valid"])
