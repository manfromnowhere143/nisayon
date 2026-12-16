"""Three-process G1 experiment. Separate the observation driver from the command port."""

import socket
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from subprocess import Popen
from time import monotonic_ns as clock
from time import process_time_ns, thread_time_ns
from types import SimpleNamespace

from examples.qualification.actuator_receipt.receiver import read, send
from nisayon.engine.contact_rules import assess, same
from nisayon.engine.io import digest
from nisayon.qualification.models import fields

from ..ricci_recovery import service
from ..ricci_service.native import plant_for
from ..ricci_state.trial import Channel
from ..ricci_timing.contract import HORIZON, PERIOD, job_key, proposal, startup
from ..ricci_timing.pace import staged
from ..ricci_timing.plant import check_assets
from ..ricci_warning import runtime
from .driver import job
from .port import Port, encoder, prepare


@contextmanager
def driver(spec, log):
    parent, child = socket.socketpair()
    with parent, child:
        parent.settimeout(15)
        fd = child.fileno()
        command = [sys.executable, "-m", "experiments.ricci_receiver.driver", str(fd)]
        with Popen(command, pass_fds=(fd,)) as process:
            child.close()
            try:
                with parent.makefile("rwb") as stream:
                    send(stream, [spec["route"], spec["driver"], spec["wait_ns"]])
                    same(read(stream), process.pid, "driver process")
                    log["driver_pid"] = process.pid
                    yield stream
                    send(stream, None)
                    log["driver_count"], log["driver_cpu"] = read(stream)
                same(process.wait(timeout=10), 0, "driver exit")
            finally:
                if process.poll() is None:
                    process.kill()


def worker(ports):
    class Publish(Channel):
        """Preserve the A digest handshake. Price publication after the validation stamp."""

        def _exchange(self, request, slot):
            tick = request["tick"]
            key = job_key(request)
            sent = clock()
            send(self.stream, request)
            reply = read(self.stream)
            received = clock()
            feedback = proposal(reply, key, tick)
            with self.lock:
                validated = clock()
                slot.update(sent=sent, reply=reply, received=received, validated=validated)
                if reply["accept"]:
                    ports[tick].offer(key, "worker", reply["torque"], reply["release"])
            generating = clock()
            responding = clock()
            send(self.stream, feedback)
            done = fields(read(self.stream), {"key", "ack", "free"})
            same(done["key"], key, "unrelated worker receipt")
            with self.lock:
                slot.update(ack=done["ack"], free=done["free"], ready=clock())
            self.responses[tick] = generating, responding, feedback

    return contextmanager(
        runtime.local(
            service.connect.__wrapped__,
            Popen=runtime.process,
            trial=SimpleNamespace(Channel=Publish),
        )
    )


def publish_local(row, port, packet):
    """Use only the delivered encoder channel, its timing and the prior admission."""
    start = clock()
    velocity = encoder(packet["observation"], packet["tick"])
    torque = prepare(packet["last"], velocity)
    row["local"] = [start, clock()]
    port.offer(port.key, "backup", torque)


def through_driver(stream, link, packet, port, row, route):
    cpu = thread_time_ns()
    row["sending"] = clock()
    send(stream, [port.tick, packet["target"]])
    send(stream, packet)
    data = read(stream)
    row["returned"] = clock()
    job_data = data["job"]
    same(job_key(job_data), port.key, "driver changed a job")
    same(data["key"], port.key, "driver returned the wrong frame")
    row["driver"] = data["marks"]
    row["driver_cpu"] = data["cpu"]
    row["verified"] = clock()
    if route == "inline":
        port.offer(data["key"], "backup", data["backup"])
    else:
        same(data["backup"], None, "unexpected backup")
        if route == "relay":
            publish_local(row, port, job_data)
    row["offered"] = clock()
    if row["offered"] <= port.edge:
        row["job"] = link.start(job_data)
    row["transport_cpu"] = thread_time_ns() - cpu


def deliver(spec, port, packet, row, transport, stream, link):
    cpu = thread_time_ns()
    if port.tick == spec["source"]:
        staged(packet["target"] + service.DELAY)
    row["released"] = clock()
    same(job_key(job(packet)), port.key, "source frame changed")
    # Separate lanes: driver backpressure cannot consume a later direct release.
    if spec["route"] == "direct":
        publish_local(row, port, packet)
    f = transport.submit(through_driver, stream, link, packet, port, row, spec["route"])
    row["source_cpu"] = thread_time_ns() - cpu
    return f


def measure(spec):
    begin, total_cpu = clock(), process_time_ns()
    check_assets()
    epoch = digest(spec)
    log = {"jobs": []}
    ports, events, tasks = [], [], []
    connect = worker(ports)
    with (
        driver(spec, log) as stream,
        connect(epoch, spec, log) as link,
        ThreadPoolExecutor(1) as transport,
        ThreadPoolExecutor(1) as source,
    ):
        last = link.initial
        plant = plant_for(spec, last)
        pending = startup(last)
        streak = 0
        origin = clock() + 60_000_000
        times = [begin, clock()]
        for tick in range(HORIZON):
            if tick in (650, 725):
                times.append(clock())
            target = origin + tick * PERIOD
            staged(target)
            row = dict(tick=tick, woke=clock(), job=None, local=None)
            plant.latch(pending)
            row["latched"] = clock()
            obs = plant.observation(tick)
            row["sampled"] = clock()
            packet = dict(
                epoch=epoch, tick=tick, target=target, last=last, repeats=streak, observation=obs
            )
            port = Port(tick, target, job_key(job(packet)))
            ports.append(port)
            row["sensor"] = digest(obs)
            row["key"] = port.key
            row["queued"] = clock()
            task = source.submit(deliver, spec, port, packet, row, transport, stream, link)
            tasks.append(task)
            motion = plant.advance(tick)
            row["integrated"] = clock()
            staged(port.edge)
            kind, command = port.close()
            row.update(choice=kind, sealed=port.closed, picked=clock())
            if command is None:
                # No qualifying command. Retain a diagnostic simulation with the original
                # fallback, never credit this interval or suffix as deadline-compliant.
                task.result(timeout=10).result(timeout=10)
                command = port.stored["backup"]["command"]
            row.update(
                selected=clock(),
                issued=command,
                applied=digest(pending),
                velocity=encoder(obs, tick),
                **motion,
            )
            events.append(row)
            pending = command
            if command["accept"]:
                last, streak = command["torque"], 0
            else:
                streak += 1
            end = plant.end(streak)
            if end:
                break
        stop = clock()
        for task in tasks:
            task.result(timeout=10).result(timeout=10)
    for row, port in zip(events, ports, strict=True):
        row["stored"] = port.evidence()
        if not row["job"]:
            row["job"] = None
        row["taken"] = log["taken"].get(row["tick"])
    del log["taken"]
    times += [stop] * (5 - len(times))
    cost = {
        name: times[i + 1] - times[i]
        for i, name in enumerate(("setup_ns", "task_ns", "park_ns", "inspect_ns"))
    }
    cost.update(
        cpu_ns=process_time_ns() - total_cpu,
        total_ns=stop - begin,
        terminal_repeats=streak,
        guard_ticks=sum(not row["issued"]["accept"] for row in events),
        host_misses=sum(
            r["job"] is not None and r["job"]["validated"] > ports[r["tick"]].edge for r in events
        ),
    )
    trace = plant.trace(spec, end, cost)
    result = assess(trace, spec)
    log.update(
        spec=spec,
        initial=link.initial,
        origin=origin,
        begin=begin,
        stop=stop,
        drained=clock(),
        events=events,
        trace=trace,
        measured=result,
    )
    return log
