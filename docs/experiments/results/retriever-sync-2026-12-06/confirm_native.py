"""Execute declared traces through a native MP worker and Dora dispatch plus I/O.

Run with the pinned Retriever source and its regression module on PYTHONPATH.
The Dora arm does not launch a Dora daemon or distributed graph.
"""

import hashlib
import json
import sys
from pathlib import Path
from queue import Queue

import retriever
from retriever.flow import Latest
from retriever.flow.clock import Synchronized
from retriever.rt.backend.dora.scheduler import DoraScheduler
from retriever.rt.backend.multiprocessing.channel import MPChannel
from retriever.rt.backend.multiprocessing.executor import MPExecutor
from retriever.rt.backend.multiprocessing.mp_context import MP_CTX
from retriever.rt.step import IOStep
from test_synchronized_timestamp_domain_rt import EncodePair


def run_mp(case):
    queues = {key: MP_CTX.Queue() for key in ("left", "right", "output")}
    inputs = {key: MPChannel(queues[key], buffer_size=32) for key in ("left", "right")}
    worker = MPExecutor(
        "sync-confirmation",
        Synchronized("left", "right"),
        inputs=inputs,
        outputs={"value": [MPChannel(queues["output"], buffer_size=32)]},
        adapters={key: Latest() for key in inputs},
        flow=EncodePair(),
    )
    observed = []
    try:
        worker.start()
        for index, stamp in enumerate(case["timestamps"]):
            for key in inputs:
                queues[key].put((stamp, case[key][index]))
        while len(observed) < len(case["timestamps"]):
            item = queues["output"].get(timeout=5)
            observed.append(item)
            if item[0] == case["timestamps"][-1]:
                break
    finally:
        worker.stop()
        worker.join(timeout=5)
        if worker.is_alive():
            worker.terminate()
            worker.join(timeout=5)
        for queue in queues.values():
            queue.close()
            queue.join_thread()
    assert worker.exitcode == 0
    return observed


def run_dora_dispatch(case):
    inputs = {}
    for key in ("left", "right"):
        queue = Queue()
        for stamp, value in zip(case["timestamps"], case[key], strict=True):
            queue.put((stamp, value))
        inputs[key] = MPChannel(queue, buffer_size=32)
        inputs[key].drain()
    output_queue = Queue()
    output = MPChannel(output_queue, buffer_size=32)
    scheduler = DoraScheduler(Synchronized("left", "right"))
    flow = EncodePair()
    for _ in case["timestamps"]:
        result = scheduler.next(inputs)
        assert result.should_execute
        IOStep(
            inputs, result.fields_to_sample, output_types=flow.output_types, now=result.now
        ).sample(flow.input_types, {key: Latest() for key in inputs}, now=result.now).transform(
            flow.step
        ).publish({"value": [output]})
    assert not scheduler.next(inputs).should_execute
    return [output_queue.get_nowait() for _ in case["timestamps"]]


def main():
    source, inputs_path, output_path = map(Path, sys.argv[1:])
    source = source.resolve()
    assert Path(retriever.__file__).resolve().is_relative_to(source)
    inputs_raw = inputs_path.read_bytes()
    rows = []
    for case in json.loads(inputs_raw)["cases"]:
        expected = [
            (stamp, 1000 * left + right)
            for stamp, left, right in zip(
                case["timestamps"], case["left"], case["right"], strict=True
            )
        ]
        for name, execute in [("mp_worker", run_mp), ("dora_dispatch_io", run_dora_dispatch)]:
            actual = execute(case)
            rows.append(
                {
                    "case": case["name"],
                    "path": name,
                    "expected": expected,
                    "actual": actual,
                    "matches": actual == expected,
                }
            )
    result = {
        "module_origin": retriever.__file__,
        "mp_scheduler_sha256": hashlib.sha256(
            (source / "src/retriever/rt/backend/multiprocessing/scheduler.py").read_bytes()
        ).hexdigest(),
        "input_sha256": hashlib.sha256(inputs_raw).hexdigest(),
        "rows": rows,
        "scope": "Native CPU execution; Dora dispatch and I/O only, not distributed transport.",
    }
    output_path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"matches": [row["matches"] for row in rows]}))


if __name__ == "__main__":
    main()
