"""Source-bound contribution experience, selected as data for the existing investigator.

This verifies records and prepares bounded evidence. It does not establish truth,
rank opportunities, promote procedures, invoke a model, execute work or send messages.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path

from nisayon.engine.io import decode_json
from nisayon.records import atomic_json

SCHEMA = "nisayon.contribution_memory.v1"
DEFAULT = "docs/contributions/learning/2026-12-06/catalog.json"
MAX_BYTES = 256 * 1024  # Existing engagement investigator's total evidence bound.
MAX_SOURCE_BYTES = 4 * 1024 * 1024
MAX_SOURCES = 64
MAX_TOTAL_SOURCE_BYTES = 16 * 1024 * 1024
ID = re.compile(r"[a-z0-9][a-z0-9-]{0,79}\Z")
SHA = re.compile(r"[a-f0-9]{64}\Z")
COMMIT = re.compile(r"[a-f0-9]{40}\Z")
AUTHORITY = "Evidence only; no permission, procedure promotion or independent truth follows."


def _object(value: object, fields: str) -> dict:
    if not isinstance(value, dict) or set(value) != set(fields.split()):
        raise ValueError(f"Expected object fields: {fields}")
    return value


def _text(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected nonempty text")
    return value


def _strings(value: object) -> list[str]:
    if not isinstance(value, list) or not value or len(value) > 64:
        raise ValueError("Expected 1..64 text entries")
    return [_text(x) for x in value]


def _time(value: object) -> datetime:
    stamp = datetime.fromisoformat(_text(value).replace("Z", "+00:00"))
    if stamp.utcoffset() is None:
        raise ValueError("Timestamp must have a timezone")
    return stamp


def _read(root: Path, relative: str, limit: int) -> bytes:
    _text(relative)
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts or path.as_posix() != relative:
        raise ValueError("Expected canonical repository-relative path")
    target = root / path
    if any(p.is_symlink() for p in [target, *target.parents] if p != root.parent):
        raise ValueError("Symlinked memory evidence is not admitted")
    if not target.resolve().is_relative_to(root) or not target.is_file():
        raise ValueError(f"Missing or external evidence: {relative}")
    with target.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"Evidence exceeds byte bound: {relative}")
    return data


def _identified(rows: object, label: str) -> dict[str, dict]:
    if not isinstance(rows, list) or not 1 <= len(rows) <= 64:
        raise ValueError(f"Expected 1..64 {label}")
    found = {}
    for row in rows:
        if not isinstance(row, dict) or not ID.fullmatch(_text(row.get("id"))):
            raise ValueError(f"Invalid {label} identifier")
        if row["id"] in found:
            raise ValueError(f"Duplicate {label} identifier")
        found[row["id"]] = row
    return found


def load(root: Path, relative: str = DEFAULT) -> tuple[dict, str]:
    """Read one frozen catalogue and verify every declared local source binding.

    Hashes detect changed bytes, not forged claims, false timestamps or omissions.
    Callers must separately establish provenance, semantic support and live state.
    """
    root = root.resolve(strict=True)
    raw = _read(root, relative, MAX_BYTES)
    catalog = _object(
        decode_json(raw),
        "schema recorded_at scope portfolio sources episodes procedures",
    )
    if catalog["schema"] != SCHEMA:
        raise ValueError("Unsupported contribution memory schema")
    recorded = _time(catalog["recorded_at"])
    _text(catalog["scope"])
    sources = _identified(catalog["sources"], "sources")
    if len(sources) > MAX_SOURCES:
        raise ValueError("Too many sources")
    total = 0
    paths = set()
    portfolio = None
    for key, source in sources.items():
        _object(source, "id path sha256 description")
        _text(source["description"])
        if not SHA.fullmatch(_text(source["sha256"])) or source["path"] in paths:
            raise ValueError("Invalid digest or duplicate source path")
        paths.add(source["path"])
        data = _read(root, source["path"], MAX_SOURCE_BYTES)
        total += len(data)
        if total > MAX_TOTAL_SOURCE_BYTES:
            raise ValueError("Total source bytes exceed bound")
        if hashlib.sha256(data).hexdigest() != source["sha256"]:
            raise ValueError(f"Source bytes changed: {source['path']}")
        if key == catalog["portfolio"]:
            portfolio = decode_json(data)
    if not isinstance(portfolio, dict) or not isinstance(portfolio.get("records"), list):
        raise ValueError("Portfolio must bind a retained ledger with records")
    portfolio_keys = [row.get("key") for row in portfolio["records"] if isinstance(row, dict)]
    if (
        len(portfolio_keys) != len(portfolio["records"])
        or not all(isinstance(key, str) and key for key in portfolio_keys)
        or len(set(portfolio_keys)) != len(portfolio_keys)
    ):
        raise ValueError("Invalid or duplicate portfolio records")
    episodes = _identified(catalog["episodes"], "episodes")
    for episode in episodes.values():
        _object(
            episode,
            "id family thread role observed_on selection sources technical integration "
            "owner_value cost limitations",
        )
        if not ID.fullmatch(_text(episode["family"])):
            raise ValueError("Invalid episode family")
        if not re.fullmatch(
            r"https://github.com/[^/\s]+/[^/\s]+/pull/[1-9][0-9]*", _text(episode["thread"])
        ):
            raise ValueError("Expected canonical PR URL")
        if episode["role"] not in {"authored_external", "review_qualification"}:
            raise ValueError("Unknown contribution role")
        if date.fromisoformat(_text(episode["observed_on"])) > recorded.date():
            raise ValueError("Observation postdates retention")
        _text(episode["selection"])
        refs = _strings(episode["sources"])
        if len(set(refs)) != len(refs) or not set(refs) <= sources.keys():
            raise ValueError("Unknown or duplicate episode sources")
        technical = _object(episode["technical"], "status summary")
        if technical["status"] not in {"supported", "mixed", "refuted", "historical"}:
            raise ValueError("Unknown technical outcome")
        _text(technical["summary"])
        integration = _object(episode["integration"], "status commit receipt summary")
        if integration["status"] not in {
            "merged",
            "author_adopted",
            "delivered",
            "closed_superseded",
            "closed_corrected_reference",
        }:
            raise ValueError("Unknown integration outcome")
        commit = integration["commit"]
        if commit is not None and not COMMIT.fullmatch(_text(commit)):
            raise ValueError("Invalid integration commit")
        if integration["status"] in {"merged", "author_adopted"} and commit is None:
            raise ValueError("Adoption needs an exact commit")
        if integration["receipt"] not in refs:
            raise ValueError("Integration receipt must be an episode source")
        _text(integration["summary"])
        value = _object(episode["owner_value"], "status reason")
        # v1 retains observed contributions and proposed lessons, not value certificates.
        if value["status"] != "unmeasured":
            raise ValueError("v1 cannot certify owner value from contribution outcomes")
        _text(value["reason"])
        cost = _object(episode["cost"], "status description")
        if cost["status"] not in {"unknown", "partial"}:
            raise ValueError("v1 retains incomplete cost; no complete-cost claim")
        _text(cost["description"])
        _strings(episode["limitations"])
    for procedure in _identified(catalog["procedures"], "procedures").values():
        _object(
            procedure,
            "id status derived_from applicability steps counterexamples invalidated_by evaluation",
        )
        if procedure["status"] != "candidate":
            raise ValueError("Only candidate procedures are admitted; promotion is separate")
        origins = _strings(procedure["derived_from"])
        if len(set(origins)) != len(origins) or not set(origins) <= episodes.keys():
            raise ValueError("Unknown or duplicate procedure origins")
        for field in ("applicability", "steps", "counterexamples", "invalidated_by"):
            _strings(procedure[field])
        evaluation = _object(
            procedure["evaluation"], "status comparison later_cases interference measures"
        )
        if evaluation["status"] != "not_run":
            raise ValueError("v1 does not promote evaluated procedures")
        for field in ("comparison", "later_cases", "interference"):
            _text(evaluation[field])
        _strings(evaluation["measures"])
    return catalog, hashlib.sha256(raw).hexdigest()


def select(
    root: Path,
    relative: str,
    procedure_ids: list[str],
    *,
    as_of: str,
    exclude_families: list[str] | None = None,
) -> dict:
    """Select whole procedures with all origins; never drop an inconvenient origin.

    This is a recorded-time/family guard, not an isolation boundary. A past lesson
    newly inferred today cannot enter an earlier task just because its PR is old.
    """
    catalog, sha = load(root, relative)
    if _time(catalog["recorded_at"]) > _time(as_of):
        raise ValueError("Memory was recorded after the task cutoff")
    if not 1 <= len(procedure_ids) <= 8 or len(set(procedure_ids)) != len(procedure_ids):
        raise ValueError("Select 1..8 distinct procedures")
    procedures = {row["id"]: row for row in catalog["procedures"]}
    if not set(procedure_ids) <= procedures.keys():
        raise ValueError("Unknown procedure; search the catalogue before selection")
    selected = [procedures[key] for key in procedure_ids]
    origin_ids = {key for row in selected for key in row["derived_from"]}
    episodes = [row for row in catalog["episodes"] if row["id"] in origin_ids]
    excluded = set(exclude_families or [])
    if any(not isinstance(x, str) or not ID.fullmatch(x) for x in excluded):
        raise ValueError("Invalid excluded family")
    if any(row["family"] in excluded for row in episodes):
        raise ValueError("Selected procedure depends on an excluded case family")
    source_ids = {key for row in episodes for key in row["sources"]}
    packet = {
        "schema": "nisayon.contribution_memory.selection.v1",
        "catalog": {"path": relative, "sha256": sha, "recorded_at": catalog["recorded_at"]},
        "as_of": as_of,
        "excluded_families": sorted(excluded),
        "procedures": selected,
        "episodes": episodes,
        "sources": [row for row in catalog["sources"] if row["id"] in source_ids],
        "authority": AUTHORITY,
        "limits": "Source bindings checked at selection. Read the sources; revalidate live state "
        "and applicability before reuse. Selection is not proof of isolation or learning benefit.",
    }
    if len(json.dumps(packet, ensure_ascii=False, indent=2).encode()) > MAX_BYTES:
        raise ValueError("Selection exceeds investigator evidence bound")
    return packet


def main() -> int:
    app = argparse.ArgumentParser(description=__doc__)
    app.add_argument("command", choices=["verify", "select"])
    app.add_argument("--root", type=Path, default=Path.cwd())
    app.add_argument("--catalog", default=DEFAULT)
    app.add_argument("--procedure", action="append", default=[])
    app.add_argument("--as-of")
    app.add_argument("--exclude-family", action="append", default=[])
    app.add_argument("--output", type=Path)
    args = app.parse_args()
    try:
        if args.command == "verify":
            if args.procedure or args.as_of or args.exclude_family or args.output:
                raise ValueError("Selection options require select")
            catalog, sha = load(args.root, args.catalog)
            result = {
                "status": "source_bindings_verified_not_truth",
                "catalog_sha256": sha,
                "episodes": len(catalog["episodes"]),
                "candidate_procedures": len(catalog["procedures"]),
                "authority": AUTHORITY,
            }
        else:
            if not args.as_of:
                raise ValueError("Selection requires an explicit --as-of task cutoff")
            result = select(
                args.root,
                args.catalog,
                args.procedure,
                as_of=args.as_of,
                exclude_families=args.exclude_family,
            )
            if args.output:
                atomic_json(args.output, result)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (ValueError, OSError, TypeError) as exc:
        print(json.dumps({"status": "refused", "reason": str(exc)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
