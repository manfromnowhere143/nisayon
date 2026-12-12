"""Check frontier-register coverage without treating registration as qualification.

Default exit status covers structure, bindings and inventory coverage. The report
always exposes pending reviews and changed source. --require-qualified also fails
for incomplete scientific/engineering qualification; it does not perform it.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tomllib
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

from nisayon.engine.io import decode_json

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = Path("docs/engineering")
CODE_SUFFIXES = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".mjs",
    ".cjs",
    ".sh",
    ".zsh",
    ".rs",
    ".c",
    ".cpp",
    ".h",
    ".css",
    ".wgsl",
    ".yml",
    ".yaml",
    ".toml",
    ".ini",
    ".cfg",
    ".xml",
    ".urdf",
    ".xacro",
    ".sdf",
    ".glsl",
    ".vert",
    ".frag",
    ".metal",
    ".cu",
    ".cuh",
    ".proto",
    ".ipynb",
}
CONFIG_NAMES = {
    ".gitattributes",
    ".gitignore",
    ".python-version",
    ".node-version",
    "Dockerfile",
    "justfile",
    "Makefile",
    "package.json",
    "package-lock.json",
    "uv.lock",
    "AGENTS.md",
    "CLAUDE.md",
    "CMakeLists.txt",
    "setup.cfg",
    "tox.ini",
}


def candidates(root: Path) -> list[str]:
    raw = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root
    )

    def component(p: str) -> bool:
        path = Path(p)
        if path.suffix == ".xml" or not path.suffix:
            try:
                with _local_file(root, p).open("rb") as stream:
                    prefix = stream.read(4096)
            except (OSError, ValueError):
                return True  # Missing or external candidates must remain visible.
            if path.suffix == ".xml":
                # JUnit outputs are evidence, not executable robot configuration.
                return re.match(rb"\s*(?:<\?xml[^>]*>\s*)?<testsuites?[\s/>]", prefix) is None
            if prefix.startswith(b"#!"):
                return True
        return (
            path.suffix in CODE_SUFFIXES
            or path.name in CONFIG_NAMES
            or path.match("tsconfig*.json")
            or ("requirements" in path.name and path.suffix in {".txt", ".in"})
        )

    return sorted(
        {
            p
            for p in raw.decode().split("\0")
            if p and not p.startswith(("output/", "tmp/")) and component(p)
        }
    )


def _local_file(root: Path, relative: str) -> Path:
    path = root / relative
    if not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"missing_or_external_file:{relative}")
    return path


def dependency_declarations(root: Path) -> list[dict]:
    """Read every Git-visible Python/npm manifest without executing or resolving it.

    Markers and extras are retained, not evaluated against this machine. Historical
    declarations are evidence, not requests to install or upgrade dependencies.
    Requirements-file options and dynamic setup code need separate body review.
    """
    declarations = []

    def add(relative, group, requirement, name=None):
        if not isinstance(requirement, str):
            raise ValueError(f"invalid_dependency:{relative}:{group}")
        if name is None:
            name = "python:" + canonicalize_name(Requirement(requirement).name)
        declarations.append(
            {"manifest": relative, "group": group, "name": name, "requirement": requirement}
        )

    for relative in candidates(root):
        filename = Path(relative).name
        if filename == "pyproject.toml":
            config = tomllib.loads(_local_file(root, relative).read_text())
            project = config.get("project", {})
            groups = {
                "project.dependencies": project.get("dependencies", []),
                "build-system.requires": config.get("build-system", {}).get("requires", []),
                "tool.uv.override-dependencies": config.get("tool", {})
                .get("uv", {})
                .get("override-dependencies", []),
            }
            groups.update(
                ("project.optional-dependencies." + group, values)
                for group, values in project.get("optional-dependencies", {}).items()
            )
            groups.update(
                ("dependency-groups." + group, values)
                for group, values in config.get("dependency-groups", {}).items()
            )
            for group, values in groups.items():
                for value in values:
                    if isinstance(value, dict) and group.startswith("dependency-groups."):
                        # All groups are inventoried; an include adds no new name.
                        if (
                            set(value) != {"include-group"}
                            or value["include-group"] not in config["dependency-groups"]
                        ):
                            raise ValueError(f"unsupported_dependency_group:{relative}")
                        continue
                    add(relative, group, value)
        elif filename == "package.json":
            frontend = decode_json(_local_file(root, relative).read_bytes())
            # This retained scientific package shares npm's conventional filename.
            # Its dependency block describes a measured runtime, not npm packages.
            if frontend.get("schema") == "nisayon.screen.execution-package.v1":
                continue
            for group in (
                "dependencies",
                "devDependencies",
                "optionalDependencies",
                "peerDependencies",
            ):
                for name, requirement in frontend.get(group, {}).items():
                    add(relative, group, requirement, "npm:" + name)
    return sorted(
        declarations, key=lambda d: (d["manifest"], d["group"], d["name"], d["requirement"])
    )


def dependencies(root: Path) -> set[str]:
    return {d["name"] for d in dependency_declarations(root)}


def _review_matches(root: Path, entry: dict) -> bool:
    review = entry.get("review", {})
    if not isinstance(review, dict):
        return False
    if review.get("source_sha256") != entry["sha256"]:
        return False
    try:
        raw = _local_file(root, review["reference"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != review["sha256"]:
            return False
        evidence = decode_json(raw)
        return evidence.get("verified_components", {}).get(entry["path"]) == entry["sha256"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def _date(value: str) -> str:
    from datetime import date

    parts = value.split("-")
    if len(parts) == 1:
        value += "-01-01"
    elif len(parts) == 2:
        value += "-01"
    return date.fromisoformat(value).isoformat()


def validate(root: Path, register: dict, sources: dict, inventory: dict) -> dict:
    errors = []
    cutoff = _date(register["cutoff"])
    # The literature cutoff constrains publications, not when engineers can
    # evaluate them. A later assessment must name its own date explicitly.
    assessed_on = _date(register.get("assessed_on", register["cutoff"]))
    if register["schema"] != "nisayon.engineering.decision_register.v1":
        errors.append("unsupported_register_schema")
    if (
        sources["schema"] != "nisayon.engineering.sources.v1"
        or sources["cutoff"] != register["cutoff"]
    ):
        errors.append("source_scope_mismatch")
    source_ids = [s["id"] for s in sources["sources"]]
    if len(set(source_ids)) != len(source_ids):
        errors.append("duplicate_source_id")
    for source in sources["sources"]:
        if not source.get("url", "").startswith("https://") or not source.get("inspection"):
            errors.append(f"unsupported_source:{source['id']}")
        if source["date"] is not None and _date(source["date"]) > cutoff:
            errors.append(f"source_after_cutoff:{source['id']}")
    rows = register["decisions"]
    ids = [r["id"] for r in rows]
    if len(ids) != 25 or set(ids) != {f"S{i:02d}" for i in range(1, 26)}:
        errors.append("all_25_unique_subsystems_required")
    pending = []
    allowed_status = {
        "software_verified",
        "retained_implementation",
        "interface_prepared",
        "proposed",
    }
    for row in rows:
        for field in (
            "subsystem",
            "comparative_evidence",
            "selected_technique",
            "selection_rationale",
            "verification_results",
            "remaining_limitations",
            "next_qualification",
            "independent_evaluation",
        ):
            if not row.get(field):
                errors.append(f"missing_{field}:{row['id']}")
        if len(row["contemporary_alternatives"]) < 2:
            errors.append(f"missing_comparator:{row['id']}")
        if not row["verified_supporting_literature"] or not set(
            row["verified_supporting_literature"]
        ) <= set(source_ids):
            errors.append(f"unknown_literature:{row['id']}")
        if row["implementation_status"] not in allowed_status:
            errors.append(f"unsupported_implementation_status:{row['id']}")
        if _date(row["reviewed_on"]) > assessed_on:
            errors.append(f"review_after_assessment:{row['id']}")
        for path in row["implementation_paths"] + [
            v["reference"] for v in row["verification_results"]
        ]:
            candidate = root / path
            if not candidate.resolve().is_relative_to(root.resolve()) or not candidate.exists():
                errors.append(f"missing_or_external_evidence:{path}")
        pending.append(
            {
                "id": row["id"],
                "status": row["implementation_status"],
                "next_qualification": row["next_qualification"],
            }
        )
    entries = inventory["components"]
    if inventory["schema"] != "nisayon.engineering.component_inventory.v1":
        errors.append("unsupported_inventory_schema")
    if len({e["path"] for e in entries}) != len(entries):
        errors.append("duplicate_component")
    current = set(candidates(root))
    recorded = {e["path"] for e in entries}
    for path in sorted(current - recorded):
        errors.append(f"uninventoried_component:{path}")
    changed, removed, body_pending = [], [], []
    for entry in entries:
        path = root / entry["path"]
        if not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]):
            errors.append(f"invalid_component_digest:{entry['path']}")
        if not set(entry["decisions"]) <= set(ids) or not entry["decisions"]:
            errors.append(f"component_without_decision:{entry['path']}")
        if not path.resolve().is_relative_to(root.resolve()):
            errors.append(f"external_component:{entry['path']}")
            continue
        current_digest = None
        if not path.is_file():
            removed.append(entry["path"])
        else:
            current_digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if current_digest != entry["sha256"]:
                changed.append(entry["path"])
        verified = entry["review_status"] == "bounded_software_verified"
        review_current = (
            current_digest == entry["sha256"] and _review_matches(root, entry)
            if verified
            else False
        )
        if verified and not review_current:
            errors.append(f"stale_or_unbound_component_review:{entry['path']}")
        if not review_current:
            body_pending.append(entry["path"])
    declared_dependencies = inventory["dependencies"]
    dependency_names = [d["name"] for d in declared_dependencies]
    if len(set(dependency_names)) != len(dependency_names):
        errors.append("duplicate_dependency")
    declarations = dependency_declarations(root)
    for name in sorted({d["name"] for d in declarations} - set(dependency_names)):
        errors.append(f"dependency_without_decision:{name}")
    if inventory.get("dependency_declarations") != declarations:
        errors.append("dependency_declarations_changed_or_unrecorded")
    for row in declared_dependencies:
        if row.get("review_status") == "body_review_pending":
            if not row.get("rationale") or not row.get("decisions"):
                errors.append(f"incomplete_dependency_record:{row['name']}")
            continue
        if (
            len(row.get("alternatives", [])) < 2
            or not row.get("rationale")
            or not row.get("review_status")
        ):
            errors.append(f"incomplete_dependency_record:{row['name']}")
    return {
        "structural_status": "invalid" if errors else "valid",
        "engineering_qualification": "incomplete",
        "cutoff": cutoff,
        "assessed_on": assessed_on,
        "subsystems": len(rows),
        "sources": len(source_ids),
        "components": len(entries),
        "dependencies": len(dependency_names),
        "dependency_declarations": len(declarations),
        "dependency_reviews_pending": sum(
            row.get("review_status") != "bounded_software_verified" for row in declared_dependencies
        ),
        "errors": errors,
        "changed_since_inventory": changed,
        "removed_since_inventory": removed,
        "component_body_reviews_pending": len(body_pending),
        "pending_subsystems": pending,
        "scope": "Coverage, identities and declared review status only; this check never certifies research superiority, physical truth or deployment readiness",
    }


def current_inventory(root: Path, inventory: dict) -> dict:
    """Apply an additive coverage record; never replace dated assessments."""
    overlay_path = root / DIRECTORY / "component-inventory-current.json"
    if not overlay_path.exists():
        return inventory
    overlay = decode_json(overlay_path.read_bytes())
    if overlay.get("schema") != "nisayon.engineering.inventory_overlay.v1":
        raise ValueError("unsupported_inventory_overlay")
    expected = {
        "decision-register-2026-12-03.json",
        "sources-2026-12-03.json",
        "component-inventory-2026-12-03.json",
    }
    if set(overlay["basis"]) != expected:
        raise ValueError("inventory_overlay_basis_incomplete")
    for name, sha in overlay["basis"].items():
        if hashlib.sha256((root / DIRECTORY / name).read_bytes()).hexdigest() != sha:
            raise ValueError(f"inventory_overlay_basis_changed:{name}")
    _date(overlay["captured_on"])
    result = dict(inventory)
    for field, key in (("components", "path"), ("dependencies", "name")):
        additions = overlay[field]
        if len({row[key] for row in additions}) != len(additions):
            raise ValueError(f"duplicate_inventory_overlay_{field}")
        rows = {row[key]: row for row in inventory[field]}
        rows.update((row[key], row) for row in additions)
        result[field] = list(rows.values())
    result["dependency_declarations"] = overlay["dependency_declarations"]
    return result


def main():
    app = argparse.ArgumentParser(description=__doc__)
    app.add_argument("--require-qualified", action="store_true")
    app.add_argument("--root", type=Path, default=ROOT)
    args = app.parse_args()
    root = args.root.resolve()
    try:
        register = decode_json(
            (root / DIRECTORY / "decision-register-2026-12-03.json").read_bytes()
        )
        sources = decode_json((root / DIRECTORY / "sources-2026-12-03.json").read_bytes())
        inventory = decode_json(
            (root / DIRECTORY / "component-inventory-2026-12-03.json").read_bytes()
        )
        inventory = current_inventory(root, inventory)
        report = validate(root, register, sources, inventory)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        app.exit(2, f"Invalid engineering register: {exc}\n")
    print(json.dumps(report, indent=2))
    raise SystemExit(
        bool(report["errors"])
        or (args.require_qualified and report["engineering_qualification"] != "qualified")
    )


if __name__ == "__main__":
    main()
