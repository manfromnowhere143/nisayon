"""Narrow JSON at boundaries that require an object before field validation."""

from nisayon.engine.io import decode_json


def require_record(value: object, reason: str = "Expected a JSON object") -> dict:
    if not isinstance(value, dict):
        raise ValueError(reason)
    return value


def decode_record(raw: bytes | str, reason: str = "Expected a JSON object") -> dict:
    return require_record(decode_json(raw), reason)
