# Sharded conversion must preserve what the reader consumes

6 December 2026. Local qualification of [LeRobot #5627](https://github.com/huggingface/lerobot/pull/5627),
by farfriend, at `24d05d906ef99005508ccd389c481b7dcddd4bda`.
The original contribution and converter remain the author's work. The tested
amendment and reproduction were [delivered on the existing PR](https://github.com/huggingface/lerobot/pull/5627#issuecomment-7455365031)
on 6 December; the [delivery receipt](delivery.json) records the readback.
The author adopted all four corrections and the regressions in `f8bb64e` and
requested a rerun. That rerun passes; maintainer acceptance and merge remain pending.

## 14 December · Separate CLI workers

[The worker handoff study](worker-handoff/README.md) checks the later
`e246ebd` revision. Correct placement preserved every tested row. Exchanging
two whole worker directories changed all 22 action windows in a two-camera
example. The proposed check refused all five wrong placements of three
workers before replacing output. One worker reading different camera data
still passed the assignment check. The earlier results below retain their
original source identities.

## Author-requested recheck

At `f8bb64e5b689abe84fadbbd3149724f8dc318d7a`, the unchanged upstream suite
passes **7 tests with zero skips** on macOS arm64, Python 3.12.13. The converter
and test file match the previously tested amendment byte for byte. Each process
verified its imports against the clean author checkout; the existing locked
environment was reused without dependency changes.

New conversions of the four existing fixtures preserve all **1,385 numeric rows
and 58 two-camera video rows**, including forced file rotation. PyAV and
TorchCodec each pass the 116 camera-frame identity checks. Source and copied
fixture hashes match before and after execution. These are new executions on
reused fixtures, not fresh independent confirmation. The original sequential
comparisons and negative controls retain their earlier scope.

The [recheck record](author-recheck.json) retains the author's request, source
identities, results and seven command receipts. They total 23.435 seconds of
measured command time, excluding preparation and review. The
[JUnit record](author-recheck-tests.xml) records the seven cases; pytest also
reported one assertion-rewrite warning for an already imported `anyio` module.
The [confirmation](https://github.com/huggingface/lerobot/pull/5627#issuecomment-7460486389)
was posted once and read back; see the [receipt](author-recheck-delivery.json).
Multiprocessing, Hub transport and policy training remain untested.

To rerun the author suite in a clean checkout of that exact commit with the
locked `dataset`, `test` and `dev` extras installed:

```sh
HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 uv run --no-sync pytest \
  tests/scripts/test_convert_dataset_v21_to_v30_sharded.py -q
```

The original investigation below remains bound to `24d05d9` and its local amendment.

A conversion can preserve every stored row while changing the action window or
camera frame returned to training. LeRobot v3 resolves episodes through
metadata over shared files. That makes the native reader, with expectations
fixed from the source before conversion, the relevant endpoint.
See the [official format](https://huggingface.co/docs/lerobot/en/lerobot-dataset-v3)
and [pinned reader](https://github.com/huggingface/lerobot/blob/24d05d906ef99005508ccd389c481b7dcddd4bda/src/lerobot/datasets/dataset_reader.py).

## Findings

The original three posted tests pass. Four added regression cases fail on the
unchanged converter; all seven pass with the [local amendment](candidate-with-tests.patch).
The native experiment separately checks every assigned state digest, action
window, padding flag, episode/frame label, timestamp and camera-frame identity.

| Stage | Native observation | Implication |
| --- | --- | --- |
| Unchanged sequential control | 620 numeric rows and 22 video-bearing rows pass | The development fixtures can be consumed correctly |
| Original sharded video | `IndexError` in a non-first worker | A global episode number indexes a shard-local metadata list |
| Worker indexing corrected | Pooling raises `KeyError (0, 0)`; manifests list no videos despite written MP4s | Manifest discovery uses the old directory order; pooling's chunk parsing also needs the v3 layout |
| Worker and path corrections only | 8 wrong camera-frame identities across 4 rows; 9 additional row reads raise errors | Pooling shifts timestamps across separate MP4 timelines |
| Original sharded numeric data | 303 wrong action windows and padding flags; one additional read error, among 620 requests | A per-file prefix is added to indices that already span all files in a shard |
| Complete local amendment | Both development fixtures pass without mismatches | Correct indices, paths and file-local timestamps preserve the tested consumer contract |
| Frozen candidate, fresh constructed fixtures | 765 numeric rows and 36 video-bearing rows pass, with three shards and forced file rotation | Confirmation supports this declared configuration, not arbitrary datasets |

The 303 incorrect windows and 303 incorrect padding flags concern the same rows;
they are not 606 separate failed rows. A read completing does not imply correct
identity. The video result is staged: the original worker failure prevents it
from reaching the later pooling failures.

Across development and confirmation, the amendment passes **1,385 numeric rows
and 58 video-bearing rows**, including 116 camera-frame checks. Both PyAV and
TorchCodec consume all 58 video-bearing rows correctly. Both also reproduce the
8 incorrect identities and 9 read errors in the intermediate timestamp case.
These are repeated software observations, not independent robot trials.

Three negative controls replace actual MP4 contents without changing metadata
or frame counts: exchange two frames, substitute the other camera, or substitute
a frame from another source episode. The reader-based oracle detects all three.
Source codec admission has maximum tile error 2/255; the predeclared acceptance
threshold is 4/255. These markers test association, not natural-image quality.

## Why this method

| Alternative | What it can establish here | Decision |
| --- | --- | --- |
| Successful conversion, row counts, raw table equality | Storage completion and content preservation | Retained as useful checks; they miss corrupted temporal queries |
| Metadata equality against sequential conversion | Agreement between two conversion paths | Useful regression, but not an independent source-identity oracle |
| Source-marked frames and source-derived action windows through the native reader | Whether consumers receive the intended episode, camera, frame and action | Selected; exact identities are known and the real decoder is executed |
| Learned image similarity or a new validation framework | Broader approximate matching or another schema layer | Not required for these exact constructed identities; would add unqualified behavior |
| PyAV or TorchCodec | Different supported video-reading paths | Both executed. TorchCodec is upstream's preferred backend; no speed ranking is claimed |

This extends Nisayon's existing source-marked OpenWAM/GR00T qualification method.
It does not introduce a new converter, general dataset validator or scientific
method. New code is an experiment adapter and regression evidence. Existing
Nisayon command receipts retain invocation, source context, exit status and logs.

The minimal correction keeps the author's sharding architecture: local list
indices are relative to the shard start; video discovery and chunk parsing use
the v3 path; each shard receives one global row prefix; copied MP4 timestamps
remain local to their file. No new dependency or dataset format is introduced.
The [candidate identity](candidate-freeze.json), [results](results.json) and
[environment](environment.json) bind the exact scope.

## Reproduce

Python 3.12 and the upstream locked `dataset`, `test` and `dev` extras were used
on macOS 14.4 arm64. CPU only; no model, hardware or Hub upload. H.264 encoding
must be available. The [source identities](source-identities.json) pin upstream
files and the four fixture manifests. Source data is constructed in v2.1 format
with native Parquet and LeRobot video writers; it is not a recording made by a
historical v2.1 recorder.

In a separate, empty scratch directory:

```sh
git clone --filter=blob:none --no-checkout https://github.com/huggingface/lerobot.git
cd lerobot
git fetch origin pull/5627/head
git -c filter.lfs.process= -c filter.lfs.smudge=cat -c filter.lfs.required=false \
  checkout 24d05d906ef99005508ccd389c481b7dcddd4bda
uv sync --locked --python 3.12 --extra dataset --extra test --extra dev
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1
```

The checkout retains unused LFS pointers; these tests construct their own data.
Set `NISAYON_CASE` to the absolute directory containing this report.
Set `NISAYON_SCRATCH` to an empty, dedicated directory. Each output name must
be new; the harness refuses replacement. With the unchanged converter:

```sh
uv run --no-sync python "$NISAYON_CASE/native_case.py" build \
  --source "$NISAYON_SCRATCH/video" --result "$NISAYON_SCRATCH/build.json"
uv run --no-sync python "$NISAYON_CASE/native_case.py" run \
  --source "$NISAYON_SCRATCH/video" --output "$NISAYON_SCRATCH/sequential" \
  --result "$NISAYON_SCRATCH/sequential.json"
uv run --no-sync python "$NISAYON_CASE/native_case.py" run --mode sharded \
  --source "$NISAYON_SCRATCH/video" --output "$NISAYON_SCRATCH/original" \
  --result "$NISAYON_SCRATCH/original.json"
```

The last command is expected to fail. Preserve its files before another worker
run: upstream itself replaces per-shard directories. Apply the tested patch and
use a fresh source directory for the candidate:

```sh
git apply "$NISAYON_CASE/candidate-with-tests.patch"
uv run --no-sync pytest tests/scripts/test_convert_dataset_v21_to_v30_sharded.py -q
uv run --no-sync python "$NISAYON_CASE/native_case.py" build --panel confirmation \
  --source "$NISAYON_SCRATCH/fresh" --result "$NISAYON_SCRATCH/fresh-build.json"
uv run --no-sync python "$NISAYON_CASE/native_case.py" run --mode sharded --shards 3 \
  --source "$NISAYON_SCRATCH/fresh" --output "$NISAYON_SCRATCH/fresh-output" \
  --result "$NISAYON_SCRATCH/fresh-result.json"
uv run --no-sync python "$NISAYON_CASE/native_case.py" inspect --video-backend torchcodec \
  --source "$NISAYON_SCRATCH/fresh" --output "$NISAYON_SCRATCH/fresh-output" \
  --result "$NISAYON_SCRATCH/fresh-torchcodec.json"
```

Use `build --kind data` for the wide numeric fixture. Its positive 1 MB limit
forces real Parquet rotation; confirmation also forces actual MP4 rotation.
The small upstream pytest regressions mock only file-size probes to avoid large
fixtures; the separate native experiments do not mock them.

Run `oracle_controls.py --dataset OUTPUT --source SOURCE --output NEW_DIRECTORY
--result NEW_RESULT.json` on the admitted **development** video candidate.
Its first packed file must contain the first two source episodes.
`python audit.py` checks the retained result identities and accounting; it does
not reexecute LeRobot or establish an honest producer.

## Limits and next action

Confirmation uses fresh constructed identities, lengths and packing layouts
after freezing the candidate. It is neither blinded nor independently selected.
Single-process worker invocation qualifies shard contents and pooling; actual
multiprocessing, distributed workers, Hub transport, full policy training,
Windows/Linux, depth streams, long GOPs and arbitrary schemas remain untested.
No downstream policy improvement, physical accuracy or owner-cost advantage
follows.

The 27 retained command records total 124.655 seconds of measured command wall
time, including the failed fixture attempt and expected failing comparisons.
Some ran concurrently; this is not total elapsed work or complete engineering
cost. Setup, reasoning, writing and review are outside that sum. Initial Git LFS,
Python-version and encoder-name setup failures are retained in the private
execution record, rather than counted as converter failures.

The author's subsequent rerun request is completed above. Keep any further
contribution small, preserve their ownership and refresh the PR before delivery.
LeRobot requires disclosure of significant AI assistance; any submission must
retain that provenance without inventing human review or co-authorship.
Camera-change qualification remains Nisayon's core roadmap. Independently
measured references, prospective owner-value comparison and Ricci's controller
regression gate remain open.
