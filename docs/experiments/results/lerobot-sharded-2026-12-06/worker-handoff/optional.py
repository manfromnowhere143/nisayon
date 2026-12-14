"""Compare the optional split with fixed-width chunks and NumPy's balanced split."""

import json
from pathlib import Path

import numpy as np
from lerobot.scripts import convert_dataset_v21_to_v30 as converter


def check(limit=64):
    counts = dict(
        preserved=0, recovered=0, balanced_would_move_existing_cuts=0, overshard_refused=0
    )
    for total in range(1, limit + 1):
        for n in range(1, total + 1):
            episodes = list(range(total))
            width = -(-total // n)
            old = [episodes[i : i + width] for i in range(0, total, width)]
            balanced = [chunk.tolist() for chunk in np.array_split(np.arange(total), n)]
            proposed = [list(converter._shard_range(total, i, n)) for i in range(n)]
            assert all(proposed) and sum(proposed, []) == episodes
            assert max(map(len, proposed)) == width
            if len(old) == n:
                assert proposed == old
                counts["preserved"] += 1
                counts["balanced_would_move_existing_cuts"] += int(balanced != old)
            else:
                assert proposed == balanced
                counts["recovered"] += 1
        try:
            converter._shard_range(total, 0, total + 1)
        except ValueError:
            counts["overshard_refused"] += 1
        else:
            raise AssertionError((total, total + 1))
    return counts


if __name__ == "__main__":
    assert Path(converter.__file__).resolve().is_relative_to(Path.cwd() / "src")
    print(json.dumps(check(), sort_keys=True))
