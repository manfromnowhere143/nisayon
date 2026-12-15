"""The old and new slider revisions never form a Cartesian product of files."""

import hashlib
import itertools
import json
from pathlib import Path

import pytest

from nisayon import review
from nisayon.engine import slider_native, succession
from nisayon.engine import succession_review as reader
from nisayon.engine._slider_history import ARCHIVED_READER, COMPATIBLE_READER
from nisayon.qualification.bundle import _read_bundle
from nisayon.qualification.models import Assessment, positive

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "docs/reviews/sdk-discovery-2026-12-14"
ARCHIVES = [
    r for r in json.loads((CORPUS / "inputs.json").read_bytes()) if r["format"] == reader.BUNDLE
]


@pytest.fixture(scope="module")
def root():
    assert len(ARCHIVES) == 6
    _, files, _ = _read_bundle(
        ROOT / ARCHIVES[0]["path"], schema=reader.BUNDLE, identity_field="campaign_sha256"
    )
    return json.loads(files["evidence/0000.json"])


@pytest.mark.parametrize("row", ARCHIVES, ids=[Path(r["path"]).name for r in ARCHIVES])
def test_archived_checkpoint_matches_entire_retained_report(row):
    result = review.review(
        ROOT / row["path"], expected_sha256=row["sha256"], checkpoint=row["checkpoint"]
    )
    expected = next(
        r for r in json.loads((CORPUS / "responses.json").read_bytes()) if r["path"] == row["path"]
    )
    raw = json.dumps(
        result["result"], sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()
    assert result["status"] == "reviewed"
    assert hashlib.sha256(raw).hexdigest() == expected["result_sha256"]


def test_only_two_exact_tuples(root):
    bindings = root["plan"]["bindings"]
    live = slider_native._sources()
    assert tuple(live[k] for k in ("evaluator", "io", "models", "bundle")) == COMPATIBLE_READER
    for revision in set(itertools.product(*zip(ARCHIVED_READER, COMPATIBLE_READER, strict=True))):
        evaluator, decoder, models, bundle = revision
        source = dict(bindings["source"], io=decoder, models=models, bundle=bundle)
        test = dict(bindings, evaluator=evaluator, source=source)
        if revision in (ARCHIVED_READER, COMPATIBLE_READER):
            reader._bindings(test)
        else:
            with pytest.raises(ValueError, match="frozen evaluator"):
                reader._bindings(test)


@pytest.mark.parametrize("index", range(4))
def test_local_drift_stops_historical_review(monkeypatch, root, index):
    hashes = iter(COMPATIBLE_READER[:index] + ("0" * 64,) + COMPATIBLE_READER[index + 1 :])
    monkeypatch.setattr(reader, "file_digest", lambda _: next(hashes))
    with pytest.raises(ValueError, match="frozen evaluator"):
        reader.Ledger(root)


def test_review_does_not_permit_new_production(monkeypatch, root):
    legacy = reader.Ledger(root)
    current = slider_native._sources()
    evaluator = current.pop("evaluator")
    monkeypatch.setattr(succession, "_read", lambda *_: legacy)
    monkeypatch.setattr(
        slider_native,
        "bindings",
        lambda: dict(legacy.plan["bindings"], source=current, evaluator=evaluator),
    )
    with pytest.raises(ValueError, match="producer changed"):
        succession._open(None, None)


def test_record_requires_object_and_positive_keeps_strict_numbers():
    with pytest.raises(ValueError, match="object"):
        Assessment(b"[]").record()
    for bad in (True, 0, float("inf"), float("nan"), "1", object(), type("Alias", (int,), {})(1)):
        with pytest.raises(ValueError):
            positive(bad, "test", maximum=1)
    assert positive(1, "test", maximum=1) == positive(1.0, "test", maximum=1) == 1.0
