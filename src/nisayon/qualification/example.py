"""Create the exposed software example without a source checkout or execution."""

import json
from importlib.resources import files
from pathlib import Path


def create_example(destination: str | Path, *, clamp: bool = False) -> dict:
    """Copy public demonstration inputs into a new directory; never replace user files."""
    root = Path(destination).absolute()
    source = files("nisayon.qualification").joinpath("example_data")
    # Read the installed resources before creating any destination.
    contents = {
        name: source.joinpath(name).read_bytes()
        for name in ("case.json", "policy.py", "sdk_example.py")
    }
    scope = "Two exposed normalization vectors, not a robot or learned-policy benchmark."
    if clamp:
        scope = (
            "Three exposed normalization vectors. One tests the upper clamp during confirmation."
        )
        contents.pop("sdk_example.py")
        contents["policy.py"] += b"""

def clamped(value):
    normalized = normalize(value)
    return {"action": [min(2.0, x) for x in normalized["action"]]}
"""
        first = json.loads(contents["case.json"])
        first["premises"]["population"] = scope
        first["targets"]["candidate"]["callable"] = "clamped"
        last = {
            **first,
            "id": "upper-bound",
            "probes": [
                {
                    "id": "above",
                    "input": {"position": [40, 0, 10]},
                    "expected": {"action": [3.0, -1.0, 0.0]},
                }
            ],
        }
        for name, value in (("case.json", first), ("confirmation.json", last)):
            contents[name] = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
    root.mkdir(parents=True, exist_ok=False)
    for name, raw in contents.items():
        with (root / name).open("xb") as output:
            output.write(raw)
    return {
        "example": str(root),
        "files": sorted(contents),
        "execution": "not_started",
        "scope": scope,
    }
