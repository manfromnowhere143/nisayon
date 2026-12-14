"""Bounded capture and routing hint for the existing canonical v1 transport."""

import os
import stat
import struct
from pathlib import Path

from nisayon.qualification.bundle import MAX_ARCHIVE_BYTES, MAX_INDEX_BYTES, _json

_HEADER = struct.Struct("<4s14xI4xHH")


def capture(path: Path, *, companion: bool = False) -> bytes:
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
    if companion:
        flags |= getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("Expected a regular packet")
        raw = stream.read(MAX_ARCHIVE_BYTES + 1)
    if len(raw) > MAX_ARCHIVE_BYTES:
        raise ValueError("Packet exceeds the supported bound")
    return raw


def schema_hint(raw: bytes) -> str:
    """Read two fixed, uncompressed local headers without opening an unbounded ZIP.

    Canonical _pack sorts these before evidence/. Treat this as a hint only.
    The historical _read_bundle checks the exact schema again along with the
    entire directory, canonical encoding, sizes, names and member digests.
    """
    offset = 0
    for expected in (b"assessment.json", b"bundle.json"):
        if offset + _HEADER.size > len(raw):
            raise ValueError("Missing packet header")
        signature, size, n, extra = _HEADER.unpack_from(raw, offset)
        offset += _HEADER.size
        if (
            signature != b"PK\x03\x04"
            or extra
            or n != len(expected)
            or raw[offset : offset + n] != expected
            or offset + n + size > len(raw)
        ):
            raise ValueError("Expected a canonical Nisayon packet")
        offset += n + size
    if size > MAX_INDEX_BYTES:
        raise ValueError("Oversized packet index")
    index = _json(raw[offset - size : offset])
    if not isinstance(index, dict) or not isinstance(index.get("schema"), str):
        raise ValueError("Expected a packet format")
    return index["schema"]
