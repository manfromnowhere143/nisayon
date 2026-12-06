"""Reject changes outside the reviewed metadata-only release boundary."""

import importlib.util
import json
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parents[2] / "tools/ui/prepare_identity_release.py"
spec = importlib.util.spec_from_file_location("identity_release", SOURCE)
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


@pytest.fixture
def packet(tmp_path, monkeypatch):
    root = tmp_path / "source"
    build = root / "apps/instrument/dist"
    base = tmp_path / "retained"
    old = base / ".vercel/output/static"
    for directory in [build, old]:
        (directory / "assets").mkdir(parents=True)
        (directory / "assets/retained.js").write_text("unchangedRuntime()")
        for name in release.PAGES:
            path = directory / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                '<html><script src="/assets/retained.js"></script><script>oldIdentity()</script></html>'
            )
    for name in release.PAGES:
        (build / name).write_text(
            '<html><script src="/assets/retained.js"></script><script>newIdentity()</script></html>'
        )
    for directory in [build, old]:
        precache = [
            {"path": "index.html", "sha256": release.sha(directory / "index.html")},
            {"path": "assets/retained.js", "sha256": release.sha(directory / "assets/retained.js")},
        ]
        (directory / "sw.js").write_text(
            "const RELEASE = " + json.dumps({"precache": precache}) + ";\nunchangedWorkerPolicy();"
        )
    config = old.parent / "config.json"
    config.write_text(
        json.dumps(
            {
                "version": 3,
                "routes": [
                    {
                        "src": "/(.*)",
                        "headers": {
                            "Content-Security-Policy": "default-src 'self'; script-src 'self'; object-src 'none'; media-src 'self' https://*.mux.com"
                        },
                    },
                    {"handle": "filesystem"},
                ],
            }
        )
    )
    files = [
        {
            "path": p.relative_to(old).as_posix(),
            "sha256": release.sha(p),
            "byte_length": p.stat().st_size,
        }
        for p in old.rglob("*")
        if p.is_file()
    ]
    (base / "package-receipt.json").write_text(
        json.dumps(
            {
                "schema": "nisayon.public-package.v1",
                "files": files,
                "file_count": len(files),
                "byte_length": sum(f["byte_length"] for f in files),
                "config_sha256": release.sha(config),
            }
        )
    )
    monkeypatch.setattr(release, "ROOT", root)
    monkeypatch.setattr(
        release.subprocess,
        "check_output",
        lambda command, **kwargs: "a" * 40 + "\n" if "rev-parse" in command else b"",
    )
    return base, build, root / "artifacts/candidate"


def test_prior_publication_and_runtime_stay_byte_exact(packet):
    base, build, destination = packet
    before = {p.relative_to(base): release.sha(p) for p in base.rglob("*") if p.is_file()}
    result = release.prepare(base, destination)
    assert set(result["changed_public_paths"]) == set(release.REPLACEMENTS)
    assert result["preserved_public_files"] == 1
    assert before == {p.relative_to(base): release.sha(p) for p in base.rglob("*") if p.is_file()}
    policy = json.loads((destination / ".vercel/output/config.json").read_text())["routes"][0][
        "headers"
    ]["Content-Security-Policy"]
    assert "object-src 'none'" in policy and "media-src 'self' https://*.mux.com" in policy
    assert "'sha256-" in policy


@pytest.mark.parametrize(
    "fault", ["runtime", "worker", "retained", "unlisted", "symlink", "offline"]
)
def test_unqualified_bytes_cannot_enter_candidate(packet, fault):
    base, build, destination = packet
    old = base / ".vercel/output/static"
    if fault == "runtime":
        (build / "assets/retained.js").write_text("unreviewedRuntime()")
    elif fault == "worker":
        (build / "sw.js").write_text((build / "sw.js").read_text() + "\nchangedPolicy()")
    elif fault == "retained":
        (old / "about/index.html").write_text("unbound prior publication")
    elif fault == "unlisted":
        (old / "credentials.json").write_text("fixture-only")
    elif fault == "symlink":
        (old / "external").symlink_to(build, target_is_directory=True)
    else:
        text = (build / "sw.js").read_text()
        (build / "sw.js").write_text(text.replace(release.sha(build / "index.html"), "0" * 64))
    with pytest.raises(ValueError):
        release.prepare(base, destination)
    assert not destination.exists()


def test_preparation_never_replaces_an_existing_candidate(packet):
    base, build, destination = packet
    destination.mkdir(parents=True)
    marker = destination / "retained.txt"
    marker.write_text("preserve")
    with pytest.raises(ValueError, match="existing candidate"):
        release.prepare(base, destination)
    assert marker.read_text() == "preserve"
