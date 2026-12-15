# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["numpy==1.26.4", "scipy==1.13.1"]
# ///
"""Exploratory arithmetic, independent of the registered sequential study.

Run with uv run --script paired-fixed-review.py. No dataset or reserve access.
A single fixed look after 300 IID pairs. X is +1 for gain, -1 for loss, else 0.
Test H0: E[X] <= -0.05. Only positive support is studied. All other outcomes
lack support here. This is not a three-way or sequential approval policy.
"""

import json
from fractions import Fraction
from math import comb

import numpy as np
from scipy.stats import beta, binom, norm

N = 300
PATHS = 100_000
SEED = 20261215


def support(m, k):
    """Exact inequality for score > 17/10 at n=300 with 5-point loss margin.

    m = discordances, k = gains, s = gains - losses. With E[X] = -1/20
    the constrained MLE of q = P(X != 0) is (B + sqrt(D)) / (40*N).
    The score is (s+15)/sqrt(N*(qhat - 1/400)).
    Compare the positive terms by squaring only after checking the signs.
    """
    s = 2 * k - m
    if s <= -15:
        return False
    B = 20 * m - s
    D = B * B + 4 * N * (20 * s + N - m)
    L = 4000 * (s + 15) ** 2 - 289 * (B - 30)
    if D < 0:
        raise ArithmeticError("bad discriminant")
    return L > 0 and L * L > 289**2 * D


def thresholds():
    # At fixed q and m, gains are binomial with probability (q+E[X])/(2q).
    # Monotonicity in gains makes E[X]=-0.05 least favorable for each q.
    cuts = []
    for m in range(N + 1):
        hits = [k for k in range(m + 1) if support(m, k)]
        first = min(hits, default=m + 1)
        if hits != list(range(first, m + 1)):
            raise ArithmeticError("nonmonotone gain region")
        cuts.append(first)
    return cuts


def uniform_bound(t):
    """Exact rational Bernstein bound over every q in [0.05,1] at the null.

    Each pair is a mixture of q=0.05 (loss probability 1/20, otherwise tie)
    and q=1 (gain probability 19/40, otherwise loss). Given j draws from the
    latter component and h losses among the other N-j pairs, m=j+h.
    The boundary error is a convex combination of the N+1 probabilities
    conditional on j. Their maximum bounds every mixture, without a q grid.
    """
    coefficients = []
    for j in range(N + 1):
        tails = [0] * (N + 2)
        for b in range(j, -1, -1):
            tails[b] = tails[b + 1] + comb(j, b) * 19**b * 21 ** (j - b)
        num = sum(comb(N - j, h) * 19 ** (N - j - h) * tails[t[j + h]] for h in range(N - j + 1))
        coefficients.append(Fraction(num, 40**j * 20 ** (N - j)))
    bound = max(coefficients)
    if bound > Fraction(1, 20):
        raise ArithmeticError("cannot certify nominal level")
    return dict(upper=float(bound), exact=str(bound), maximizing_index=coefficients.index(bound))


def main():
    t = thresholds()
    m, k = np.tril_indices(N + 1)
    s = 2 * k - m
    B = 20 * m - s
    qhat = (B + np.sqrt(B * B + 4 * N * (20 * s + N - m))) / (40 * N)
    score = (s + 15) / np.sqrt(N * (qhat - 0.0025))
    z = norm.ppf(0.95)
    masks = {
        "plug_in_wald": s + 15 > z * np.sqrt(m - s**2 / N),
        "usual_score": score > z,
        "score_1.70": k >= np.array(t)[m],
    }
    if np.any(masks["score_1.70"] != (score > 1.70)):
        raise ArithmeticError("integer and direct score disagree")
    table = {}
    for percent in (6, 12, 18, 100):
        q = percent / 100
        cells = {}
        for gap, name in ((-0.05, "boundary"), (0.0, "equal")):
            p = binom.pmf(m, N, q) * binom.pmf(k, m, (q + gap) / (2 * q))
            if abs(p.sum() - 1) > 1e-11:
                raise ArithmeticError("incomplete probability mass")
            for method, yes in masks.items():
                probability = float(p[yes].sum())
                cells.setdefault(method, {})[name] = probability
                if gap == 0.0:
                    cells[method]["three_independent_equal"] = probability**3
        # Separate Monte Carlo check draws triples of counts directly.
        rng = np.random.default_rng([SEED, percent])
        wins, losses, _ = rng.multinomial(N, [(q - 0.05) / 2, (q + 0.05) / 2, 1 - q], size=PATHS).T
        hits = int((wins >= np.array(t)[wins + losses]).sum())
        cells["score_1.70"]["simulated_boundary_hits"] = hits
        cells["score_1.70"]["mc_one_sided_95_upper"] = float(beta.ppf(0.95, hits + 1, PATHS - hits))
        table[percent] = cells
    print(
        json.dumps(
            dict(
                n=N,
                paths=PATHS,
                seed=SEED,
                cells_count=len(k),
                fixed_score_170_uniform_bound=uniform_bound(t),
                discordance_percent=table,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
