"""Design-based bounds for a fixed 88-block archive using 60 uniform fresh pairs."""

from functools import cache
from math import comb

N, K = 88, 60


@cache
def interval(hits, divisor=320):
    """Invert exact hypergeometric tails at 1/divisor, without normal approximations."""
    if type(hits) is not int or not 0 <= hits <= K:
        raise ValueError("invalid sample count")
    mass = comb(N, K)
    compatible = []
    for total in range(hits, hits + N - K + 1):
        left = sum(comb(total, i) * comb(N - total, K - i) for i in range(hits))
        right = sum(comb(total, i) * comb(N - total, K - i) for i in range(hits + 1, K + 1))
        if max(left, right) * divisor < (divisor - 1) * mass:
            compatible.append(total)
    if not compatible:
        raise ArithmeticError("empty compatible set")
    return min(compatible), max(compatible)


def rectify(predicted, observed):
    """One bit per reset. Predictions fixed before selecting a uniform 60-subset."""
    if (
        len(predicted) != N
        or len(observed) != K
        or any(type(i) is not int or i not in (0, 1) for i in predicted + observed)
    ):
        raise ValueError("expected 88 predictions and 60 paired binary observations")
    up = sum(a > b for a, b in zip(observed, predicted[:K], strict=True))
    down = up + sum(predicted[:K]) - sum(observed)
    inc, dec = interval(up), interval(down)
    # Unsampled flips are constrained by the known predictions themselves.
    # A predicted one cannot contribute a positive residual (and conversely).
    remaining_ones = sum(predicted[K:])
    inc = inc[0], min(inc[1], up + N - K - remaining_ones)
    dec = dec[0], min(dec[1], down + remaining_ones)
    if inc[0] > inc[1] or dec[0] > dec[1]:
        raise ArithmeticError("incompatible residual signs")
    # Four endpoints, two residual signs and two tails per sign, at 0.05/16.
    lo = max(sum(observed), sum(predicted) + inc[0] - dec[1])
    hi = min(sum(observed) + N - K, sum(predicted) + inc[1] - dec[0])
    if lo > hi:
        raise ArithmeticError("incompatible residual bounds")
    return dict(
        up=up,
        down=down,
        rectified=sum(predicted) + N * (up - down) / K,
        lower=lo,
        upper=hi,
        discordance_upper=interval(up + down, 20)[1],
    )


def coverage(pairs):
    """Simulate whole-block subset draws from each distinct observed residual table.

    Arbitrary within-archive correlation is allowed. The probability is over sampling
    indices only, conditional on the fixed potential outcomes. It is not a reset model.
    """
    import numpy as np

    rng = np.random.default_rng(1152026)
    indices = np.array([interval(i) for i in range(K + 1)])
    results = []
    for up, down in sorted(set(pairs)):
        a, b, _ = rng.multivariate_hypergeometric([up, down, N - up - down], K, size=100_000).T
        lo = indices[a, 0] - indices[b, 1]
        hi = indices[a, 1] - indices[b, 0]
        miss = int(np.count_nonzero((lo > up - down) | (hi < up - down)))
        results.append(dict(up=up, down=down, miss=miss, paths=100_000))
    return results
