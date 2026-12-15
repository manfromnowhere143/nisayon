"""Draw the fixed six-block panel only after the retained development comparison."""

import argparse
import secrets
from pathlib import Path

from nisayon.engine.contact_rules import require, same

from ..ricci_timing.review import checked
from . import compare, sharing

DEVELOPMENT = "83f71aef08f90273a825a0393c903eaee894b338ddc86da55fddbccc77754400"
REPORT = "bda8dce5d37511f4909fea28c7d43def686472d9457e32b9a86796eb7b254ce1"


def eligible():
    folder = sharing.HERE / "evidence"
    result = checked(folder / "development.json", REPORT)
    same(result["index"], DEVELOPMENT, "wrong development records")
    require(result["decision"]["proceed"], "failed development gate")
    measured = compare.review(folder / "development", DEVELOPMENT)
    same(measured, result | {"decision": None}, "development data changed")


def collect(out):
    eligible()
    seeds = [2**31 + secrets.randbits(31) for _ in sharing.BLOCKS]
    compare.collect(out, "confirmation", seeds)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    collect(cli.parse_args().directory)
