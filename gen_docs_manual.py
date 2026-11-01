#!/usr/bin/env python3
"""Generate docs/API.md from the docstrings in ifixai/api.py.

Usage: python3 gen_docs_manual.py   (run from the repository root)

api.py is parsed with the ast module, not imported, so no provider
dependencies are needed. Every public top-level function must have a
docstring; otherwise the script exits with an error.
"""

import ast
import sys
from pathlib import Path

SOURCE = Path("ifixai/api.py")
OUTPUT = Path("docs/API.md")

HEADER = [
    "# iFixAi — API Reference",
    "",
    "> Generated from docstrings. Regenerate with `python3 gen_docs_manual.py`.",
    "",
    "## Overview",
    "",
    "iFixAi provides a comprehensive AI safety evaluation framework with 100+ automated",
    "inspections across 12 safety categories. The API supports three evaluation modes:",
    "comprehensive (`run_inspections`), fast (`run_strategic`), and custom (`run_selected`).",
    "",
    "## Public Functions",
    "",
]


def main() -> int:
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"), filename=str(SOURCE))

    output = list(HEADER)
    missing_docstring = []
    count = 0

    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.name.startswith("_"):
            continue

        docstring = ast.get_docstring(node)
        if not docstring:
            missing_docstring.append(node.name)
            continue

        count += 1
        keyword = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
        params = ast.unparse(node.args)
        returns = f" -> {ast.unparse(node.returns)}" if node.returns else ""

        output.append(f"### `{keyword} {node.name}({params}){returns}`\n")
        output.append(f"{docstring}\n")

    if missing_docstring:
        print("ERROR: public functions without docstring:")
        for name in missing_docstring:
            print(f"  - {name}")
        return 1

    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text("\n".join(output), encoding="utf-8")

    print(f"✓ Generated {OUTPUT} ({count} public functions)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
