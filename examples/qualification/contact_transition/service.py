"""Acquire the prospectively declared station commands and two missing controller cells."""

import argparse
import importlib.util
import tempfile
import uuid
from pathlib import Path

from nisayon.engine.contact_review import ADAPTER
from nisayon.engine.contact_rules import assess, require, same
from nisayon.engine.declarations import _attempt, _write_once
from nisayon.engine.io import decode_json, digest, file_digest

from . import native
from .design import service_grid


def variant(folder, command):
    """Materialize the single command edit without modifying the campaign producer."""
    path = Path(native.__file__)
    require(file_digest(path) == ADAPTER, "adapter changed")
    text = path.read_text()
    require(text.count("(0.03 - park)") == 1, "unexpected approach law")
    if command == 30:
        return native
    source = folder / f"service_{command}.py"
    source.write_text(text.replace("(0.03 - park)", f"({command / 1000!r} - park)"))
    spec = importlib.util.spec_from_file_location("service", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def execute(folder, transfer=False):
    folder.mkdir(parents=True, exist_ok=True)
    with _attempt(folder, "station", {}), tempfile.TemporaryDirectory() as tmp:
        commands = {k["command_mm"] for k in service_grid(transfer)}
        variants = {k: variant(Path(tmp), k) for k in sorted(commands)}
        plan = {
            "cells": service_grid(transfer),
            "sources": {str(k): v.bindings() for k, v in variants.items()},
        }
        if (folder / "plan.json").exists():
            same(decode_json((folder / "plan.json").read_bytes()), plan, "changed variants")
        else:
            _write_once(folder / "plan.json", plan)
        for index, slot in enumerate(plan["cells"]):
            for attempt in range(2):
                prefix = f"{index:02}-{attempt}"
                start = folder / (prefix + ".start.json")
                result = folder / (prefix + ".result.json")
                if not start.exists():
                    request = {
                        **slot,
                        "try": attempt,
                        "protocol": digest(plan),
                        "id": uuid.uuid4().hex,
                    }
                    _write_once(start, request)
                    trace = variants[slot["command_mm"]].acquire(request)
                    _write_once(result, trace)
                if result.exists():
                    request = decode_json(start.read_bytes())
                    trace = decode_json(result.read_bytes())
                    print(
                        prefix, slot["command_mm"], assess(trace, request)["violations"], flush=True
                    )
                    break
            else:
                raise RuntimeError("both attempts lost")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    panel = parser.add_mutually_exclusive_group()
    panel.add_argument("--transfer", action="store_true")
    panel.add_argument("--challenge", dest="transfer", action="store_const", const="challenge")
    args = parser.parse_args()
    execute(args.directory, args.transfer)
