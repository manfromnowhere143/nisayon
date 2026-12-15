"""Retained measurements must remain checkable without a numerical runtime."""

from collections import Counter
from xml.etree import ElementTree

from ..ricci_timing.review import checked
from . import figures, pins
from .diagnostics import compare
from .report import report
from .study import COUNT, HERE, WIDTH, decide, treatment

DATA = HERE / "evidence"


def test_confirmation_manifest():
    folder = DATA / "panel"
    index = checked(folder / "index.json", pins.PANEL)
    assert len(index["trials"]) == COUNT
    assert len(list(folder.glob("*.json.gz"))) == len(list(folder.glob("*.start.json"))) == COUNT
    seeds = [treatment(index["plan"], i)["condition"]["seed"] for i in range(COUNT)]
    assert set(Counter(seeds).values()) == {WIDTH}
    assert not set(seeds) & {3785845827, 4097732583}


def test_published_measurements_and_controlled_checksums():
    measured = report(DATA / "panel", pins.PANEL, replay=False)
    assert measured["decision"] is None
    saved = checked(DATA / "report.json", pins.REPORT)
    compare(checked(DATA / "diagnostics.json", pins.DIAGNOSTICS), saved)
    for k in ("index", "elapsed_ns", "arms", "paired_medians"):
        assert measured[k] == saved[k]
    for raw, stored in zip(measured["trials"], saved["trials"], strict=True):
        for k in raw:
            if k != "controlled":
                assert raw[k] == stored[k]

    # This checks arithmetic on retained scores. A fresh reproduction
    # still requires the native reader and recomputation of the plant.
    def blocks(kind):
        rows = saved["trials"]
        return [{r["arm"]: r[kind] for r in rows[i : i + WIDTH]} for i in range(0, COUNT, WIDTH)]

    assert decide(blocks("measured"), blocks("controlled")) == saved["decision"]


def test_figures_match_the_pinned_report_and_receiver_logs():
    for name, draw in [("services.svg", figures.services), ("deadlines.svg", figures.deadlines)]:
        svg = (HERE / name).read_bytes()
        assert svg == draw()
        root = ElementTree.fromstring(svg)
        for field in ("title", "desc"):
            assert root.findtext(f"{{http://www.w3.org/2000/svg}}{field}")
