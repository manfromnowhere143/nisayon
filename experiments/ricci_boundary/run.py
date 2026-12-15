"""Run the predeclared panel once. A started attempt is never replaced."""

import argparse
import gzip
import os
import secrets
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from time import monotonic_ns as now

from examples.qualification.actuator_receipt.receiver import read, send
from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import canonical_bytes, decode_json, file_digest, write_json
from nisayon.qualification.models import fields

from ..ricci_timing.contract import vector
from ..ricci_timing.dispatch import Calendar
from ..ricci_timing.pace import staged
from ..ricci_timing.transfer import engine
from . import service
from .protocol import ORDER, bindings, policy, prior_seeds, treatment

CHILD = [sys.executable, "-m", service.__name__]


@contextmanager
def load_process(enabled):
    if not enabled:
        yield None
        return
    report = {}
    with subprocess.Popen(CHILD + ["load"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            require(proc.stdout.readline() == b"ready\n", "missing load handshake")
            yield report
            data, _ = proc.communicate(input=b"stop\n", timeout=5)
            require(proc.returncode == 0, "load failed")
            report.update(decode_json(data))
        finally:
            if proc.poll() is None:
                proc.kill()


@contextmanager
def worker_link(epoch, condition):
    """Use the same one-thread receiver with an explicit worker timer selection."""
    from ..ricci_timing.channel import Receiver

    parent, child = socket.socketpair()
    with parent, child:
        parent.settimeout(10)
        fd = child.fileno()
        cmd = CHILD + [str(fd), condition]
        with subprocess.Popen(cmd, pass_fds=(fd,)) as proc:
            child.close()
            try:
                with parent.makefile("rwb") as stream, ThreadPoolExecutor(max_workers=1) as pool:
                    send(stream, epoch)
                    hello = fields(read(stream), {"pid", "epoch", "initial"})
                    same([hello["pid"], hello["epoch"]], [proc.pid, epoch], "worker identity")
                    require(proc.pid != os.getpid(), "worker must be separate")
                    link = Receiver(stream, pool, vector(hello["initial"]))
                    yield link
                    link.finish()
                require(proc.wait(timeout=5) == 0, "worker exit")
            finally:
                if proc.poll() is None:
                    proc.kill()


class Dispatch(Calendar):
    def __init__(self, link, queued, omitted):
        super().__init__(link, "pending" if queued else "eager")
        self.omitted = omitted

    def start(self, job):
        if job["tick"] in self.omitted:
            return None
        return super().start(job)


def acquire(spec, cell):
    condition, rule, forecast, load = cell
    calendar = policy(rule, forecast)
    execute = engine(spec["condition"]["seed"], staged)
    taken = {}

    @contextmanager
    def connect(epoch):
        with worker_link(epoch, condition) as link:
            dispatch = Dispatch(link, *calendar)
            yield dispatch
            for future in dispatch.futures:
                future.result(timeout=12)
            taken.update(dispatch.taken)

    execute.__globals__["connect"] = connect
    start = now()
    with load_process(load) as background:
        record, result = execute(spec, paced=True)
    end = now()
    for row in record["events"]:
        # A queued input expiring before service never got a job.
        if row["job"] == {}:
            row["job"] = None
    return {
        "record": record,
        "taken": [taken.get(i) for i in range(len(record["events"]))],
        "background": background,
        "start": start,
        "end": end,
    }, result


def run(out):
    from examples.qualification.contact_transition import native

    out.mkdir(parents=True, exist_ok=False)
    start = now()
    seed = 2**31 + secrets.randbits(31)
    require(seed not in prior_seeds(), "repeated seed")
    plan = {
        "id": secrets.token_hex(32),
        "seed": seed,
        "order": ORDER,
        "sources": bindings(),
        "native": native.bindings(),
    }
    write_json(out / "plan.json", plan)
    trials = []
    for i, cell in enumerate(ORDER):
        spec = treatment(plan, i)
        write_json(out / f"{i:02}.start.json", spec)
        try:
            packet, outcome = acquire(spec, cell)
            same(bindings(), plan["sources"], "source changed during campaign")
            path = out / f"{i:02}.json.gz"
            with path.open("xb") as stream:
                stream.write(gzip.compress(canonical_bytes(packet), mtime=0))
            trials.append(file_digest(path))
            print(i, *cell, outcome["outcome"], outcome["ticks"], flush=True)
        except BaseException as exc:
            write_json(
                out / f"{i:02}.failure.json", {"error": type(exc).__name__, "ns": now() - start}
            )
            raise
    write_json(out / "index.json", {"plan": plan, "trials": trials, "wall_ns": now() - start})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    run(parser.parse_args().directory)
