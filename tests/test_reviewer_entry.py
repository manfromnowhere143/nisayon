"""Keep both published results links directed at the actual result section."""

import re
from pathlib import Path


def results_alias_reaches_heading(markdown):
    return (
        re.search(r'<a name="results"></a>\s*\n## What the experiments found\s*\n', markdown)
        is not None
    )


def test_published_results_fragments_are_preserved():
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text()
    assert results_alias_reaches_heading(readme)
    assert not results_alias_reaches_heading(readme.replace('<a name="results"></a>', ""))
    assert not results_alias_reaches_heading(
        readme.replace('<a name="results"></a>', "") + '\n<a name="results"></a>\n'
    )
