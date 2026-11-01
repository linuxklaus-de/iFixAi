#!/usr/bin/env python3
"""Verify that docs/API.md matches the public functions in ifixai/api.py.

Usage: .venv/bin/python check_docs.py   (run from the repository root)

Checks that:
- Every public function is documented, and every documented function exists
- Each documented function has the same kind (def / async def)
- Each documented function has the same parameter names in the same order

Default values and type annotations are not compared: inspect renders them
with resolved module paths, so the text cannot match the source reliably.
"""

import ast
import inspect
import re
import sys
from pathlib import Path

import ifixai.api as api

API_DOC = Path("docs/API.md")
HEADER_RE = re.compile(r"^### `((?:async )?def \w+\(.*\).*)`$")


def code_functions() -> dict[str, object]:
    """Public functions defined in ifixai.api, keyed by name."""
    return {
        name: fn
        for name, fn in inspect.getmembers(api, inspect.isfunction)
        if not name.startswith("_") and fn.__module__ == api.__name__
    }


def documented_functions(text: str) -> dict[str, ast.FunctionDef | ast.AsyncFunctionDef]:
    """Parse each '### `def name(...)`' header in the doc into an AST node."""
    documented = {}
    for line in text.splitlines():
        match = HEADER_RE.match(line)
        if not match:
            continue
        node = ast.parse(match.group(1) + ": pass").body[0]
        documented[node.name] = node
    return documented


def inspect_param_names(fn) -> list[str]:
    prefixes = {inspect.Parameter.VAR_POSITIONAL: "*", inspect.Parameter.VAR_KEYWORD: "**"}
    return [
        prefixes.get(p.kind, "") + p.name
        for p in inspect.signature(fn).parameters.values()
    ]


def doc_param_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    args = node.args
    names = [a.arg for a in args.posonlyargs + args.args]
    if args.vararg:
        names.append("*" + args.vararg.arg)
    names += [a.arg for a in args.kwonlyargs]
    if args.kwarg:
        names.append("**" + args.kwarg.arg)
    return names


def main() -> int:
    if not API_DOC.exists():
        print(f"ERROR: {API_DOC} not found. Run 'python3 gen_docs_manual.py' first.")
        return 1

    public = code_functions()
    documented = documented_functions(API_DOC.read_text(encoding="utf-8"))

    errors = []
    for name in sorted(set(documented) - set(public)):
        errors.append(f"documented but not in module: {name}")
    for name in sorted(set(public) - set(documented)):
        errors.append(f"in module but not documented: {name}")

    for name in sorted(set(documented) & set(public)):
        fn = public[name]
        node = documented[name]

        is_async_code = inspect.iscoroutinefunction(fn)
        is_async_doc = isinstance(node, ast.AsyncFunctionDef)
        if is_async_code != is_async_doc:
            errors.append(f"kind drift for {name}: code is {'async def' if is_async_code else 'def'}")

        code_params = inspect_param_names(fn)
        doc_params = doc_param_names(node)
        if code_params != doc_params:
            errors.append(f"parameter drift for {name}: code {code_params} vs docs {doc_params}")

    if errors:
        print("DOC CHECK FAILED")
        for error in errors:
            print(f"  - {error}")
        return 1

    print(f"✓ DOC CHECK OK: {len(public)} public symbols, all documented, kinds and parameters match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
