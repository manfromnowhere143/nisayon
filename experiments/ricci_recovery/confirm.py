"""Require the exposed numerical and live comparisons before drawing the panel."""

import argparse
from pathlib import Path

from nisayon.engine.contact_rules import require, same

from ..ricci_timing.review import checked
from . import panel, review

BASE = panel.HERE / "evidence"
DEVELOPMENT = "8b65a34d1fdbb781963b0e057edcfc94ecbaddb37f08a51fe1200b86add6d1d4"
REPORT = "833cde1961ffb944b469338092e80d16fed7d7cac43c4dbd960d9e613d970fce"
SCREEN = "07d9f029eac06909dffa8320449dc283b8d2aba4b919e058eb26f86460ea8b1f"
CONTROLLED = {
    10: "0f644599a24a408437d27325d8201ac2a81fd1c2c25608d5e714ccc7a36c1d86",
    15: "c3811d645644054b7c7f114809d8cbe61f51c5197e8f30a96f8249e1cfe42e15",
    6: "a56abbd966cc220eafd55f5fa6d055fe6ee7d2df89f906b29448854acf5ab683",
}


def gate():
    checked(BASE / "screen.json", SCREEN)
    for case, sha in CONTROLLED.items():
        rows = checked(BASE / f"controlled/{case}.json.gz", sha)
        same([r["spec"]["policy"] for r in rows], list("AXCBD"), "wrong fixed order")
        same(rows[0]["history"], rows[1]["history"], "shadow altered motion")
    result = checked(BASE / "development.json", REPORT)
    same(result, review.review(BASE / "development", DEVELOPMENT), "changed development")
    require(
        any(r["policy"] == "C" and r["routes"].get("rescue") for r in result["trials"]),
        "no live rescue",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    gate()
    panel.collect(args.out, fresh=True)
