"""Enforceable architecture checks for risk-draw-live."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE_FILES = ["config.py", "store.py", "service.py", "draw_router.py", "app.py"]

FORBIDDEN_IMPORTS = {
    "config.py": {"store", "service", "draw_router", "app", "fastapi"},
    "store.py": {"service", "draw_router", "app", "fastapi"},
    "service.py": {"draw_router", "app", "fastapi"},
}


def main() -> int:
    errors: list[str] = []
    for rel in CORE_FILES:
        path = ROOT / rel
        if not path.is_file():
            errors.append(f"Missing required core module: {rel}")
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler):
                if node.type is None:
                    errors.append(f"{rel}:{node.lineno} bare except is forbidden")
                if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                    errors.append(f"{rel}:{node.lineno} silent except-pass is forbidden")
            if rel in FORBIDDEN_IMPORTS:
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        if top in FORBIDDEN_IMPORTS[rel]:
                            errors.append(f"{rel}:{node.lineno} forbidden dependency on {top}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split(".")[0]
                    if top in FORBIDDEN_IMPORTS[rel]:
                        errors.append(f"{rel}:{node.lineno} forbidden dependency on {top}")

    if errors:
        for err in errors:
            print(f"[ARCH-CHECK FAIL] {err}", file=sys.stderr)
        return 1
    print("arch_check OK (risk-draw-live)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
