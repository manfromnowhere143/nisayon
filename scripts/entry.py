#!/usr/bin/env python3
"""Select the workspace runtime while keeping portable arguments caller-relative."""

import os
import sys
from pathlib import Path

canonical = Path(__file__).resolve().parents[1]
root = canonical
for candidate in (Path.cwd(), *Path.cwd().parents):
    if (candidate / "nisayon.json").is_file():
        root = candidate
        break
    if (candidate / ".git").exists():
        break
python = root / ".venv/bin/python"
if not python.exists():
    raise SystemExit(f"Run uv sync --frozen in {root}")
module = "nisayon.mcp_server" if Path(sys.argv[0]).name == "nisayon-mcp" else "nisayon.cli"
# Preserve the caller's path semantics without importing Python modules from
# an unrelated owner directory. Workspace commands and MCP retain their root.
args = sys.argv[1:]
portable = module == "nisayon.cli" and (
    args[:1] in (["review"], ["qualify"], ["verify-lift-transfer"], ["discover"])
    or args[:2] == ["external-decision", "inspect"]
)
if not portable:
    os.chdir(root)
options = ["-I"] if portable else []
os.execv(str(python), [str(python), *options, "-m", module, *args])
