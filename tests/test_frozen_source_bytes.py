"""Formatting exclusions preserve these exact retained experiment sources."""

import hashlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "path,sha256",
    [
        (
            "docs/experiments/results/lerobot-sharded-2026-12-06/worker-handoff/verify_cli.py",
            "0265ba2c51d5da45f1a8ca6ef4679bc29f8d05b381cfd2ff8ce8e2014c1d66c0",
        ),
        (
            "docs/experiments/results/ricci-numerics04-2026-12-04/native-materializer-at-execution.py",
            "7e3cbb648dcc488ea6df1f4518e05d2c24f0c78bd7df23570f68d2e75f4c5435",
        ),
        (
            "experiments/ricci_brain02/evidence/executed-source/contact_audit.py",
            "2d2e0a3287ea9176d79b2c0c7a8f9696fb5b3a3a57e2be23c4ac32cab15a0e1c",
        ),
        (
            "experiments/camera_calibration01/evidence/detection-01/detect-at-execution.py",
            "ee0b35f506cf1e9979197f72a8ecadea00aadbdf0b41e5058f2eb2ab0ad67c9d",
        ),
    ],
)
def test_retained_execution_source_is_unchanged(path, sha256):
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == sha256
