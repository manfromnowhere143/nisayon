"""Run inside a checkout of LeRobot #5627 with its src directory on PYTHONPATH."""

import json
import runpy
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from lerobot.scripts import convert_dataset_v21_to_v30 as converter


def check_ranges(limit: int) -> dict:
    """The PR explicitly tests ceiling-sized chunks. Compare a balanced alternative separately."""
    accepted = empty = 0
    for total in range(1, limit + 1):
        for count in range(1, total + 1):
            # Independent reference: slice the canonical episode list into fixed-size chunks.
            episodes = list(range(total))
            width = -(-total // count)
            chunks = [episodes[i : i + width] for i in range(0, total, width)]
            q, r = divmod(total, count)
            balanced = [
                list(range(i * q + min(i, r), (i + 1) * q + min(i + 1, r))) for i in range(count)
            ]
            assert all(balanced) and sum(balanced, []) == episodes
            if len(chunks) != count:
                empty += 1
                try:
                    converter._shard_range(total, 0, count)
                except ValueError as exc:
                    assert "has no episodes" in str(exc)
                else:
                    raise AssertionError((total, count))
            else:
                expected = [list(converter._shard_range(total, k, count)) for k in range(count)]
                assert chunks == expected
                accepted += 1
    return {
        "maximum_episode_count": limit,
        "head_layout_preserved": accepted,
        "empty_tail_rejected_up_front": empty,
        "balanced_nonempty": accepted + empty,
    }


def check_placements(base: Path) -> list[dict]:
    test = runpy.run_path("tests/scripts/test_convert_dataset_v21_to_v30_sharded.py")
    assert Path(converter.__file__).resolve().is_relative_to(Path.cwd() / "src")
    root = base / "source"
    test["_make_v21_dataset"](root, num_episodes=7)
    labels = ["episode_index", "frame_index"]
    expected = test["_read_data_frames"](root)[labels].to_numpy()
    for worker in (1, 0, 2):
        shard = converter.convert_dataset_shard(root, worker, 3, 100, 100)
        shard.rename(base / f"worker-{worker}")
    results = []
    for order in permutations(range(3)):
        for slot, worker in enumerate(order):
            (base / f"worker-{worker}").rename(base / f"source_v30_shard{slot:03d}")
        output = base / ("trial-" + "".join(map(str, order)))
        output.mkdir()
        marker = output / "previous-output"
        marker.touch()
        try:
            converter.pool_shards(root, output, 3, 100, 100)
        except ValueError as exc:
            if "manifest" not in str(exc) or order == (0, 1, 2):
                raise
            assert list(output.iterdir()) == [marker]
            result = {"refused_before_replacement": True}
        else:
            actual = test["_read_data_frames"](output)[labels].to_numpy()
            assert actual.shape == expected.shape
            assert sorted(map(tuple, actual)) == sorted(map(tuple, expected))
            result = {
                "rows": len(actual),
                "wrong_positions": int(np.any(actual != expected, axis=1).sum()),
            }
            if order == (0, 1, 2):
                assert result["wrong_positions"] == 0
        results.append({"worker_ids_in_directory_order": order, **result})
        for slot, worker in enumerate(order):
            (base / f"source_v30_shard{slot:03d}").rename(base / f"worker-{worker}")
    return results


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        evidence = {"placements": check_placements(Path(tmp))}
    if hasattr(converter, "_shard_range"):
        evidence["bounds"] = check_ranges(64)
    print(json.dumps(evidence, sort_keys=True))
