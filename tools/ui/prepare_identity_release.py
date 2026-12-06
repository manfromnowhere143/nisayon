"""Prepare a metadata-only candidate over a verified retained publication.

No network, publication-state mutation, evidence export or deployment. Existing
runtime/media/evidence bytes remain exact. Source and base-package identities
are retained separately; a candidate does not authorize its promotion.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGES = ("index.html", "about/index.html", "sdk/index.html", "portable-review/index.html")
REPLACEMENTS = (*PAGES, "sw.js")


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def prepare(base: Path, destination: Path) -> dict:
    base, destination = base.resolve(), destination.resolve()
    require(destination.is_relative_to(ROOT / "artifacts"), "Candidate must be under artifacts/")
    require(not destination.exists(), "Refusing to replace an existing candidate")
    receipt_path = base / "package-receipt.json"
    receipt = json.loads(receipt_path.read_bytes())
    old = base / ".vercel/output/static"
    build = ROOT / "apps/instrument/dist"
    require(
        {p.name for p in old.parent.iterdir()} == {"config.json", "static"},
        "Unexpected retained output structure",
    )
    require(not any(p.is_symlink() for p in old.parent.rglob("*")), "Symlink in retained output")
    expected = {ref["path"]: ref for ref in receipt["files"]}
    require(receipt["schema"] == "nisayon.public-package.v1", "Unknown retained package")
    require(len(expected) == receipt["file_count"], "Duplicate receipt paths")
    actual_paths = {p.relative_to(old).as_posix() for p in old.rglob("*") if p.is_file()}
    require(actual_paths == set(expected), "Retained package file set differs from its receipt")
    for name, ref in expected.items():
        path = old / name
        require(
            not path.is_symlink() and path.resolve().is_relative_to(old), "Unsafe retained path"
        )
        require(
            path.stat().st_size == ref["byte_length"] and sha(path) == ref["sha256"],
            "Retained bytes changed: " + name,
        )
    config_path = base / ".vercel/output/config.json"
    require(sha(config_path) == receipt["config_sha256"], "Retained routing changed")
    # A fresh build must not smuggle in a runtime or worker-policy change.
    for path in (build / "assets").iterdir():
        if path.is_file():
            name = path.relative_to(build).as_posix()
            require(
                name in expected and sha(path) == expected[name]["sha256"],
                "Runtime changed: " + name,
            )
    worker = (build / "sw.js").read_text()
    require(
        worker.split("\n", 1)[1] == (old / "sw.js").read_text().split("\n", 1)[1],
        "Worker policy changed",
    )
    release_match = re.match(r"const RELEASE = (\{[^\n]+\});", worker)
    require(release_match is not None, "Missing offline manifest")
    for ref in json.loads(release_match[1])["precache"]:
        name = ref["path"]
        require(not name.startswith("/") and ".." not in name.split("/"), "Unsafe offline path")
        source = build / name if name in REPLACEMENTS else old / name
        require(source.is_file() and sha(source) == ref["sha256"], "Offline bytes differ: " + name)
    for page in PAGES:
        html = (build / page).read_text()
        for ref in re.findall(r'(?:src|href)=["\']([^"\']+)["\']', html):
            if ref.startswith("/assets/"):
                require(ref[1:] in expected, "HTML references an unretained runtime asset")

    # Hard links avoid duplicating the retained evidence. Changed files are
    # unlinked before replacement, so the prior package's inodes stay unchanged.
    output = destination / ".vercel/output"
    output.parent.mkdir(parents=True)
    shutil.copytree(base / ".vercel/output", output, copy_function=os.link)
    static = output / "static"
    for name in REPLACEMENTS:
        target = static / name
        target.unlink()
        shutil.copyfile(build / name, target)
    config = json.loads(config_path.read_bytes())
    scripts = {
        script
        for page in static.rglob("*.html")
        for attrs, script in re.findall(r"<script\b([^>]*)>(.*?)</script>", page.read_text(), re.S)
        if not re.search(r"\bsrc\s*=", attrs)
    }
    hashes = " ".join(
        "'sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() + "'"
        for s in sorted(scripts)
    )
    csp_count = 0
    for route in config["routes"]:
        headers = route.get("headers", {})
        if "Content-Security-Policy" in headers:
            policy = headers["Content-Security-Policy"]
            require("script-src" in policy, "Missing existing script policy")
            headers["Content-Security-Policy"] = re.sub(
                r"script-src[^;]+", "script-src 'self' " + hashes, policy
            )
            csp_count += 1
    require(csp_count > 0, "No CSP policy found")
    target_config = output / "config.json"
    target_config.unlink()
    target_config.write_text(json.dumps(config, indent=2) + "\n")
    changes = []
    require(
        {p.relative_to(static).as_posix() for p in static.rglob("*") if p.is_file()}
        == set(expected),
        "Candidate file set changed",
    )
    for name, ref in expected.items():
        path = static / name
        value = {"path": name, "sha256": sha(path), "byte_length": path.stat().st_size}
        if value != ref:
            require(name in REPLACEMENTS, "Unrelated public bytes changed: " + name)
            changes.append(name)
        require(sha(old / name) == ref["sha256"], "Prior package was modified")
        expected[name] = value
    receipt.update(
        files=sorted(expected.values(), key=lambda r: r["path"]),
        byte_length=sum(r["byte_length"] for r in expected.values()),
        config_sha256=sha(target_config),
    )
    (destination / "package-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    provenance = {
        "schema": "nisayon.identity-candidate.v1",
        "source_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "source_dirty": bool(
            subprocess.check_output(
                ["git", "status", "--porcelain", "--untracked-files=normal"], cwd=ROOT
            )
        ),
        "base_receipt_sha256": sha(receipt_path),
        "candidate_receipt_sha256": sha(destination / "package-receipt.json"),
        "changed_public_paths": changes,
        "preserved_public_files": len(expected) - len(changes),
        "deployment_authorized": False,
    }
    (destination / "identity-candidate.json").write_text(json.dumps(provenance, indent=2) + "\n")
    return provenance


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.base, args.destination), indent=2))
