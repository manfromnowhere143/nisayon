# Can an installed copy reproduce the state interventions?

The [study](README.md) exposed a narrow timing margin. At release 175
the filter finished in 528,209 ns with 655,667 ns available. On the same
history both runs to the solve boundary exceeded that allowance.

I will repeat both complete eight-run panels once with the installed
wheel, pinned native dependencies and a copy of the example outside the
development checkout. The two initial smoke trajectories already matched.
The repository test suite is running concurrently on the same Mac.
This is a second-process reproducibility check under local contention.
It supplies neither a second machine nor a representative workload.

Use the published input archives unchanged, including the original
filter trajectories used as references in the landing test. Reacquire
all sixteen attempts from reset. Export separate packets and read them
with an isolated base installation. Require identical assignments, action
and state digests, observations, obligation decisions and trajectory
match indicators. Compare the time available, actual update cost and
whether each operation finished within the modeled interval. Do not
require equal measured times or replace a slow trial. A changed fit
decision refutes repeatability of that timing classification across
these two executions. Agreement cannot establish a latency bound.

The original 158-trial decision and its index stay fixed. This check is
separate and cannot open confirmation.

## Result

All sixteen histories matched, including the fall and the earlier false
prediction. One timing decision changed. The contact update at 175 went
from **127,458 ns inside** the modeled interval to **144,541 ns outside**.
The simulated task still finished because timing was imposed. I would
withhold a claim of timely execution on either run taken alone.

| Operation after the miss at 175 | Time available, ns | Initial, ns | Installed, ns |
| --- | ---: | ---: | ---: |
| Mark packet seen | 655,667 | 5,500 | 5,500 |
| Update the contact filter | 655,667 | 528,209 | 800,208 |
| Process through the solver boundary | 655,667 | 714,708 | 886,583 |
| Same, with landing state deferred | 655,667 | 721,458 | 716,917 |

The installed [observation](installed-observation.nisayon.zip) and
[landing](installed-landing.nisayon.zip) invocations took 63.195 and
63.092 s. The [receipts](installed.json) include their source revision,
timestamps, sizes and readback costs. These runs used identical exposed
conditions and a second installation on one host. Other work was running.
The comparison cannot attribute the difference to that load or estimate
a deadline miss rate.

## Compare all sixteen histories

Run from repository root. This uses the same bounded archive reader
and compares sensor sequence, command source, torque, fixture release,
integration states, task samples and decisions. The one output line
identifies the changed timing decision, with initial, installed and
available times in nanoseconds.

```sh
uv run --frozen python - <<'PY'
from hashlib import sha256
from json import loads
from examples.qualification.command_delivery.packet import read
from examples.qualification.command_delivery.review import INDEX, PACKET
from nisayon.engine.io import digest

def index(name, expected):
    data = (PACKET / name).read_bytes()
    assert sha256(data).hexdigest() == expected
    return loads(data)

original = index("index.json", INDEX)
installed = index("installed.json", "56c49917c31dd94b1c9219a920f99053128babf9c8e96b1fa9f9501c885b898a")

def panel(name, pin):
    histories = []

    def capture(record):
        commands = [
            [x["sensor"], x["source"], x["torque"], x["release"]]
            for x in record["events"]
        ]
        histories.append(digest([commands, record["states"], record["trace"]["rows"]]))

    result = read(PACKET / (name + ".nisayon.zip"), pin, observe=capture)
    return result, histories

for name in ("observation", "landing"):
    a, first = panel(name, original[name]["sha256"])
    b, second = panel("installed-" + name, installed[name]["sha256"])
    assert a["plan"] == b["plan"] and first == second and len(first) == 8
    for x, y in zip(a["trials"], b["trials"], strict=True):
        for key in ("request", "hashes", "task", "end"):
            assert x[key] == y[key]
        old, new = x[name], y[name]
        assert old["matches_prediction"] == new["matches_prediction"]
        if old["fits"] != new["fits"]:
            print(name, old["tick"], old["cost_ns"], new["cost_ns"], new["available_ns"])
PY
```

## Installation boundary

I built a wheel from the current source with `uv build --wheel` and
installed it into two fresh Python 3.12 environments using hashed exports
of the base and [native](../../../../experiments/ricci_numerics04/native/uv.lock)
locks. The base environment needs no native dependencies. The producer
also needs the G1 example, contact example, Brain 01, numerical adapter,
native lock and verified model assets. The wheel alone contains the
engine. It does not include the experiments or the archives.

An initial offline install lacked the PIQP artifact in its cache. I
retrieved it against the lock. The first isolated smoke launch lacked
the contact example's `diagnose.py` and failed before a trial started.
I included that dependency and reran the documented smoke. Both
trajectory digests and decisions matched. Moving the producer out
of the import path and inspecting from the separate base installation
reconstructed the full original report byte for byte. No distribution was
uploaded. The actual runtime, sensors and actuator handoff still
require their own measurements.
