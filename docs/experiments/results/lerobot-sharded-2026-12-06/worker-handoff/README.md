# When a complete set of workers produces the wrong dataset

14 December 2026 · [LeRobot #5627](https://github.com/huggingface/lerobot/pull/5627) by farfriend · [source tested](https://github.com/huggingface/lerobot/commit/e246ebd51f1c579cac3b864361006ee02ea1c43d)

I would keep the separate worker and pool commands and check each manifest against its assigned directory before copying any files. A worker can finish last and still belong in slot zero. I found a case where every row survived the transfer, yet every action window returned by the reader was wrong.

[The amendment with tests](assignment.patch) applies to `e246ebd`. [A separate option](optional.patch) changes one partitioning rule. The two decisions can be reviewed independently. [Measured results](results.json) include the failures, test counts, source identities and command times.

## A small reproduction

I used the PR's own fixture generator with seven episodes, three workers and 31 rows. The workers ran in order 1, 0, 2. I staged their three complete directories in all six possible orders, keeping the files and manifest together. The comparison uses the sequence of (episode index, frame index) pairs from the original Parquet files. Every successful pool contained exactly the same multiset of pairs as the source.

| Worker IDs in slots 0, 1, 2 | Wrong row positions on the PR | With the amendment |
| --- | ---: | --- |
| 0, 1, 2 | 0/31 | 0/31 |
| 0, 2, 1 | 16/31 | Rejected |
| 1, 0, 2 | 27/31 | Rejected |
| 1, 2, 0 | 31/31 | Rejected |
| 2, 0, 1 | 31/31 | Rejected |
| 2, 1, 0 | 31/31 | Rejected |

All five refusals left a pre-existing output marker intact. The misplaced directories were deliberate transfer errors. Finishing workers out of order with correct placement worked.

[Pooling](https://github.com/huggingface/lerobot/blob/e246ebd51f1c579cac3b864361006ee02ea1c43d/src/lerobot/scripts/convert_dataset_v21_to_v30.py#L630-L731) copies files in directory order and computes frame offsets in that order. It later sorts the episode records by ID. Sorting those records cannot reorder the copied frames. [LeRobot v3](https://huggingface.co/docs/lerobot/en/lerobot-dataset-v3) uses episode metadata to locate data in shared files.

The amendment checks the worker ID, worker count, expected half-open episode range and ordered episode IDs before removing a previous output. It uses the existing manifest fields and a single pass over the in-memory episode records. It adds no payload scan. It also rejects conflicting modes in both the CLI and Python entry point, rejects invalid worker selections and checks the last interval before a worker starts writing. The file-copy strategy stays intact. Allow disk space for the source, shards and pooled output together.

## What the native reader sees

I copied the [four existing fixtures](../README.md) into new temporary directories. Each worker and pool ran as a separate CLI process with Hub writes disabled. The two three-worker cases included overlapping local processes. Sequential conversions and correctly placed workers passed all 1,385 numeric rows and 58 two-camera rows on both revisions. PyAV and TorchCodec each passed all 116 camera-frame checks per revision. These are repeated checks on constructed inputs. The two backends read the same files.

| Deliberate fault | PR head | Amendment |
| --- | --- | --- |
| Missing manifest | Stopped | Stopped |
| First and last directories exchanged, 22 video rows | 22 wrong action windows, 44 wrong camera frames per decoder | Stopped before replacement |
| Same exchange, 36 video rows | 36 wrong action windows, 72 wrong camera frames per decoder | Stopped before replacement |
| Same exchange, 765 numeric rows | 765 wrong action windows | Stopped before replacement |
| `--shard-id 0 --pool-only` with valid workers | Pooled and swapped the local root | CLI rejected the combination |
| One worker saw a different camera assignment | 8/44 wrong camera frames per decoder | 8/44 wrong camera frames per decoder |

**A matching assignment cannot establish that every worker read the same input.** For the last control I exchanged the two camera files for episode zero before worker zero ran. I restored the source before the next worker and the pool. Both converters accepted the resulting manifests. A clean rerun from one fixed source passed. Use a fresh staging directory per run and pin one immutable dataset revision for all workers. A reliable check across independent machines would need evidence of the source each worker actually read. No such claim follows from this patch.

## A separate choice for uneven splits

The existing test expects worker 2 of 3 to be empty for four episodes. The first patch keeps this rule and fails before any worker writes. The optional follow-up supports all worker counts from one through the number of episodes. It changes that test to use five workers for four episodes.

For E episodes and N workers the current width is w = ceil(E/N). The last worker has work exactly when (N − 1)w < E. Keep those assignments. Otherwise, for N ≤ E, write E = qN + r with 0 ≤ r < N. Give worker i the interval starting at iq + min(i, r), with q + 1 episodes for i < r and q otherwise. Each interval ends at the next start. The first starts at zero, the last ends at E and q ≥ 1. The largest assignment has ceil(E/N) episodes, the smallest possible maximum by counting. This does not balance frames, bytes or processing time.

[The finite comparison](optional.py) enumerates all 2,080 pairs with 1 ≤ N ≤ E ≤ 64. The option preserved all 652 complete layouts. It recovered all 1,428 empty-tail cases and agreed with [NumPy array_split](https://numpy.org/doc/stable/reference/generated/numpy.array_split.html) on those cases. Always rebalancing would have moved boundaries in 217 previously complete layouts. The option rejected N = E + 1 for each of the 64 episode counts. Four episodes on three workers also passed a separate 22-row CLI conversion with both video readers. The counts describe this grid only.

## Reproduce

Start in an isolated LeRobot checkout at `e246ebd51f1c579cac3b864361006ee02ea1c43d`. Use its locked Python 3.12 environment with the dataset, test and dev extras, FFmpeg and H.264 support. Set `CASE` to the absolute directory containing this note. Commands below modify only the disposable checkout and scratch directory. The [fixture generator and reader](../native_case.py) are one directory above this note.

```sh
test "$(git rev-parse HEAD)" = e246ebd51f1c579cac3b864361006ee02ea1c43d || exit 1
uv sync --locked --python 3.12 --extra dataset --extra test --extra dev
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 PYTHONPATH="$PWD/src:$PWD"
scratch=$(mktemp -d)
export HF_HOME="$scratch/hf"
test_file=tests/scripts/test_convert_dataset_v21_to_v30_sharded.py
uv run --no-sync pytest -q "$test_file"
uv run --no-sync python "$CASE/placements.py"
uv run --no-sync python "$CASE/../native_case.py" build --kind video --panel development \
  --source "$scratch/dev-video-v2" --result "$scratch/source.json"
run_swap() {
  uv run --no-sync python "$CASE/verify_cli.py" --code "$PWD" --fixtures "$scratch" \
    --harness "$CASE/../native_case.py" --case dev-video-v2 --fault swap --out "$scratch/$1"
}
run_swap head
git apply --check "$CASE/assignment.patch"
git apply "$CASE/assignment.patch"
uv run --no-sync pytest -q "$test_file"
uv run --no-sync python "$CASE/placements.py"
run_swap corrected
```

Inspect `result.json` in each output directory. The fault driver records a completed experiment even when the nested reader detects a problem. Compare the pool exit, source preservation and reader discrepancies. The other fault names are `clean`, `missing`, `both` and `stale`. The other fixture directories are `dev-data`, `confirm-data` and `confirm-video`. Generate each with the matching kind and either the development or confirmation panel.

To test the optional partition change, continue in the amended checkout.

```sh
git apply --check "$CASE/optional.patch"
git apply "$CASE/optional.patch"
uv run --no-sync pytest -q "$test_file"
uv run --no-sync python "$CASE/optional.py"
```

The original suite passed 8/8. Applying just the new tests to the PR head gave eight passes and nine failures. The amendment passed 17/17. With the optional change, 20/20 passed. Zero skips in these four runs. The 28 recorded commands took 460.88 seconds summed across overlapping runs. This excludes setup, exploratory runs, review and a separate reproduction. It is not a speed comparison.

The [author's update](https://github.com/huggingface/lerobot/pull/5627#issuecomment-7705018831) follows [oucheer's review](https://github.com/huggingface/lerobot/pull/5627#pullrequestreview-6327720730). The earlier fixes were verified on [f8bb64e](../author-recheck.json). The patches here are local proposals against the later revision. The original converter and tests belong to the LeRobot contributors under [Apache 2.0](../source/LICENSE). AI assistance was used for the investigation, patches and write-up.

These checks ran on one macOS arm64 machine with CPU data processing. No multi-host orchestration, real Hub transfer, policy training or robot operation was tested.
