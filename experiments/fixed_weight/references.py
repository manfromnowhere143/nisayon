"""Run relative-method controls in their own pinned environment, with no selector input."""

import hashlib
import importlib.metadata
import inspect
import json
from pathlib import Path

import matplotlib
import numpy as np
from nscore.nsm import BernoulliNsmTest
from scipy.stats import beta
from sequentialized_barnard_tests import StepTest
from statistical_comparison_core import Decision, Hypothesis

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from multitest.graphical import GraphicalTest
from multitest.inference_modes import validate_inference_mode

N = 100_000
H = Hypothesis.P0LessThanP1


def fingerprint(obj):
    return hashlib.sha256(Path(inspect.getfile(obj)).read_bytes()).hexdigest()


def relative(x, y):
    # Two directional Bernoulli N-SCORE processes, using only past sufficient statistics.
    n, horizon = x.shape
    w = np.ones(n)
    best = w.copy()
    sx, sy = np.ones(n), np.full(n, 2.0)
    native = BernoulliNsmTest(H, 0.05, np.array([0.0, 1.0]))
    for t in range(horizon):
        a, b = sx / (t + 3), sy / (t + 3)
        bet = np.maximum(0.0, b - a) / (a * (1 - b) + b * (1 - a))
        w *= 1 + bet * (y[:, t] - x[:, t])
        best = np.maximum(best, w)
        sx += x[:, t]
        sy += y[:, t]
        value = native.step(int(x[0, t]), int(y[0, t])).info["P-Value"]
        if abs(value - 1 / best[0]) > 1e-12:
            raise ArithmeticError("N-SCORE native path mismatch")
    return 1 / best


def result(k):
    upper = float(beta.ppf(0.95, k + 1, N - k))
    return dict(crossings=int(k), upper=upper, passes_null_screen=upper <= 0.055)


def main():
    s = StepTest(H, 100, 0.05, random_seed=16)
    initial = dict(missing=bool(s.need_new_policy), empty=s.policy is None)
    s.load_existing_policy()
    if s.need_new_policy or len(s.policy) != 101:
        raise RuntimeError("STEP policy unavailable after explicit load")
    # One deterministic identical-stream control and two-sided tie-aware rank controls.
    for i in range(100):
        if s.step(i % 2, i % 2).decision != Decision.FailToDecide:
            raise ArithmeticError("STEP broke a tie")
    ties = np.array([[i % 2 for i in range(100)]])
    if relative(ties, ties)[0] != 1.0:
        raise ArithmeticError("N-SCORE broke a tie")
    for p in ([1.0, 1.0], [0.025, 0.9], [0.9, 0.025], [0.026, 0.026]):
        graph = GraphicalTest(2, [(0, 1), (1, 0)], inference_mode="ranking")
        if bool(graph.graphical_test(p)[0]) != (min(p) <= 0.025):
            raise ArithmeticError("native two-policy AnyRank first rejection mismatch")
        plt.close("all")
    try:
        validate_inference_mode("comparison")
    except ValueError:
        pass
    else:
        raise ValueError("AnyRank contract changed")
    # Check reverse alternation under the corrected package.
    reverse = BernoulliNsmTest(Hypothesis.P0MoreThanP1, 0.05, np.array([0.0, 1.0]))
    reverse_path = [float(reverse.step(*pair).info["P-Value"]) for pair in ((1, 0), (0, 1))]
    rng = np.random.default_rng(1152026)
    step = score = rank = 0
    for offset in range(0, N, 5000):
        x, y = rng.integers(0, 2, (2, 5000, 100), dtype=np.int8)
        pos, neg = relative(x, y), relative(y, x)
        score += np.count_nonzero(pos <= 0.05)
        rank += np.count_nonzero(np.minimum(pos, neg) <= 0.025)
        for j, (a, b) in enumerate(zip(x.tolist(), y.tolist(), strict=True)):
            s.random_seed = np.random.SeedSequence([1152026, 1, offset + j])
            s.reset()
            for u, v in zip(a, b, strict=True):
                if s.step(u, v).decision == Decision.AcceptAlternative:
                    step += 1
                    break
    return dict(
        versions={
            p: importlib.metadata.version(p)
            for p in (
                "nscore",
                "statistical-comparison-core",
                "sequentialized-barnard-tests",
                "numpy",
                "scipy",
            )
        },
        source_sha256={
            cls.__name__: fingerprint(cls) for cls in (StepTest, BernoulliNsmTest, GraphicalTest)
        },
        anyrank_commit="4d16a972811d03780919a97c98790850a7cd0dea",
        initial_STEP=initial,
        explicit_load_STEP="available",
        reverse_nscore=reverse_path,
        null="two independent Bernoulli(0.5) streams, first crossing by 100 pairs",
        paths=N,
        seed=1152026,
        alternating_identical_control="no crossings",
        STEP=result(step),
        NSCORE=result(score),
        AnyRank_two_directional_NSCORE=result(rank),
        A2=None,
        reason="These native relative tests do not implement the absolute target plus three paired noninferiority margins. AnyRank excludes comparison mode.",
    )


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, indent=2))
