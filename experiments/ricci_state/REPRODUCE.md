# Reproduce N122

Run from the repository root with Python 3.12. The [freeze](https://github.com/manfromnowhere143/nisayon/commit/ebd324de15b17f0fa44286606f21d74a438c8164)
predates enrollment. The [index](evidence/panel/index.json) binds all
50 measured attempts. The [reviewed hashes](pins.py) also cover the
development comparison, pilot and reports. Keep a trusted revision.
Giving an arbitrary writer control of code and digests provides no
authentication.

## Check without the simulator

The base repository environment can verify the assignment, source
bindings, timestamps, acknowledgements, checkpoint transitions, actuator
order and task signals. A pure read withholds the decision. Add
`--full` for trial records and timing distributions.

```sh
export PYTHONPATH="$PWD/src:$PWD/experiments/ricci_brain01"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
M=experiments.ricci_state
.venv/bin/python -m "$M.report"
.venv/bin/python -m "$M.figures"
```

The [figure check](figures.py) reads the pinned report and both original
timing records. It compares the SVGs byte for byte. Use `--write` only
when intentionally rebuilding them. The [trial table](MEASUREMENTS.md#which-trials-completed)
lists the same outcomes in block order.

## Recompute the histories

Use the [Brain 01 lock](../ricci_brain01/uv.lock) and the pinned
[external models](../ricci_brain01/reference.json). The existing
[fetcher](../ricci_brain01/ricci_brain/model.py) checks the files.
Retain the [Unitree notice](../ricci_brain01/UNITREE_G1_LICENSE.txt).

```sh
(cd experiments/ricci_brain01 && uv sync --frozen --python 3.12)
P="$PWD/experiments/ricci_brain01/.venv/bin/python"
"$P" -c 'from ricci_brain.model import fetch_reference; fetch_reference()'
"$P" -m "$M.develop"
"$P" -m "$M.report" --replay
"$P" -m "$M.diagnostics"
"$P" -m pytest --import-mode=importlib -o addopts='' -q \
  experiments/ricci_state experiments/ricci_boundary experiments/ricci_timing \
  experiments/ricci_research experiments/ricci_brain01/tests experiments/ricci_brain02/tests
```

Development checks the published full/full and other/other histories and
the five fixed arms. The measured reader reruns every started job with
its recorded timing eligibility. It reconstructs each fallback and the
plant, checks the trial report and regenerates the assigned comparison
when additional host stalls occurred. The diagnostic pass independently
runs all 50 assigned schedules from reset and compares both motion and
solver records to the first pass. The two passes concern the same seeds.
Neither reproduces host delays. Exact numerical results may be platform
dependent. The index identifies the environment used.

## Temporary storage for the tests

The [Brain 01 evidence tests](../ricci_brain01/tests/test_evidence.py)
capture a model and compress it for replay. Both copies briefly coexist.
Each capture now owns a [temporary directory](https://docs.python.org/3.12/library/tempfile.html#tempfile.TemporaryDirectory)
inside the test directory. It releases the files as soon as the test
finishes with that episode, including when capture raises an exception.
Relying solely on [pytest retention](https://docs.pytest.org/en/stable/how-to/tmp_path.html)
left earlier copies in place while later tests ran.

For a local comparison I ran the evidence test file alone before and
after the change, each time under a new temporary root. I sampled the
combined logical size of `*.mjb` and `*.mjb.gz` there at 5 ms intervals.
The observed peak fell from 330 MiB to 122 MiB. At pytest exit the old
run retained 250 MiB of models and the new one retained none. These
are samples of two runs on one machine. They exclude the reference
assets, environments and other test files. Allow extra space or set
`TMPDIR` to a volume with room before running the suite.

## Collect a separate panel

Use a fresh destination and a quiet host. The command runs a local worker
process and a paced simulator. Keep research activity and real hardware
separate. A full horizon occupies 16 seconds plus overhead. Every start is
recorded before running. Archive any incomplete enrollment and its failure
before investigating. Never replace a failed trial within a panel.

```sh
out="$(mktemp -d)/panel"
"$P" -m "$M.acquire" "$out"
```

For a separate enrollment, retain the index digest externally and
supply it as `PIN`. This reads only the specified directory. It leaves
the published evidence unchanged.

```sh
"$P" -m "$M.report" --directory "$out" --sha256 "$PIN" --replay --full
```

Before treating any further run as fresh confirmation, exclude every
previously released seed, including this panel, in a new frozen design.
The historical code checks the prior draws known at its own freeze.
