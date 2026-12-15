"""One symbol at reset. No type or duration for the current job enters the decoder."""

import argparse
import gzip
import secrets
from contextlib import contextmanager
from pathlib import Path
from time import monotonic_ns as now

from nisayon.engine.contact_rules import require, same
from nisayon.engine.io import canonical_bytes, digest, file_digest, write_json

from ..ricci_timing.contract import WINDOW
from ..ricci_timing.dispatch import Calendar
from ..ricci_timing.pace import staged
from ..ricci_timing.review import checked
from ..ricci_timing.transfer import assignment, engine
from .advice import solve
from .certificate import verify
from .protocol import HERE, bindings, prior_seeds
from .run import worker_link


def sources():
    return bindings() | {
        name: file_digest(HERE / name)
        for name in (
            "INFORMATION.md",
            "MESSAGES.md",
            "advice.py",
            "certificate.py",
            "messages.py",
            "message_review.py",
        )
    }


def design():
    books = [solve(q) for q in (False, True)]
    for book in books:
        verify(book)
    same(books[0]["viable"], books[1]["viable"], "different case sets")
    return [
        {
            "pair": pair,
            "queued": q,
            "symbol": next(
                i for i, word in enumerate(books[q]["messages"]) if pair in word["cases"]
            ),
        }
        for n, pair in enumerate(books[0]["viable"])
        for q in ((False, True) if n % 2 == 0 else (True, False))
    ]


class Decoder:
    def __init__(self, queued, symbol):
        self.submit = frozenset(solve(queued)["messages"][symbol]["submit_after"])
        self.history = ""

    def offer(self, tick):
        return tick not in WINDOW or self.history in self.submit

    def observe(self, tick, on_time):
        if tick in WINDOW:
            require(tick == 225 + len(self.history), "decision history out of order")
            self.history += ("+" if on_time else "-") if self.offer(tick) else "."


def envelope(job, pair):
    if job["tick"] in WINDOW and job["tick"] not in pair:
        return {**job, "hold": "before"}
    return job


class Feedback(Calendar):
    def __init__(self, link, queued, decoder, route):
        super().__init__(link, "pending" if queued else "eager")
        self.decoder = decoder
        self.route = route
        self.tick = 0

    def start(self, job):
        require(job["tick"] == self.tick and job["hold"] == "none", "unexpected input to scheduler")
        if not self.decoder.offer(self.tick):
            return None
        return super().start(self.route(job))

    def select(self, slot, target):
        reply = super().select(slot, target)
        self.decoder.observe(self.tick, reply is not None)
        self.tick += 1
        return reply


def specification(plan, i):
    return {**assignment(plan["seed"]), "case": "ordinary", "trial": i, "plan": digest(plan)}


def acquire(plan, i):
    cell = plan["order"][i]
    decoder = Decoder(cell["queued"], cell["symbol"])
    taken = {}
    execute = engine(plan["seed"], staged)

    @contextmanager
    def connection(epoch):
        # All symbols use the same staged 41 ms worker. Only the transport
        # adapter has the hidden pair, which it uses after the decision.
        with worker_link(epoch, "B41") as link:
            client = Feedback(
                link, cell["queued"], decoder, lambda job: envelope(job, cell["pair"])
            )
            yield client
            for future in client.futures:
                future.result(timeout=12)
            taken.update(client.taken)

    execute.__globals__["connect"] = connection
    record, score = execute(specification(plan, i), paced=True)
    for row in record["events"]:
        if row["job"] == {}:
            row["job"] = None
    return {
        "record": record,
        "history": decoder.history,
        "taken": [taken.get(t) for t in range(len(record["events"]))],
    }, score


def run(out, primary):
    from examples.qualification.contact_transition import native

    order = design()
    out.mkdir(parents=True, exist_ok=False)
    begin = now()
    seed = 2**31 + secrets.randbits(31)
    require(seed not in prior_seeds() | {primary["plan"]["seed"]}, "reused seed")
    plan = {
        "seed": seed,
        "order": order,
        "previous": digest(primary["plan"]),
        "sources": sources(),
        "native": native.bindings(),
    }
    write_json(out / "plan.json", plan)
    trials = []
    for i, cell in enumerate(order):
        write_json(out / f"{i:02}.start.json", specification(plan, i))
        try:
            packet, score = acquire(plan, i)
            same(plan["sources"], sources(), "study source changed")
            path = out / f"{i:02}.json.gz"
            with path.open("xb") as f:
                f.write(gzip.compress(canonical_bytes(packet), mtime=0))
            trials.append(file_digest(path))
            print(i, cell, packet["history"], score["outcome"], score["ticks"], flush=True)
        except BaseException as exc:
            write_json(
                out / f"{i:02}.failure.json", {"error": type(exc).__name__, "ns": now() - begin}
            )
            raise
    write_json(out / "index.json", {"plan": plan, "trials": trials, "wall_ns": now() - begin})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    from .pins import INDEX

    run(args.directory, checked(HERE / "evidence/index.json", INDEX))
