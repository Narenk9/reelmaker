"""domain/ and engine/ must stay pure: no IO, network or clock imports."""

import ast
from pathlib import Path

ROOT = Path(__file__).parents[1] / "reelmaker_worker"
FORBIDDEN = {
    "asyncio", "datetime", "fastapi", "httpx", "os", "random", "requests",
    "secrets", "socket", "subprocess", "time", "urllib",
}  # fmt: skip
BUILD_TOOLS = {"export_schemas.py"}


def imported_modules(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    return names


def test_domain_and_engine_import_nothing_impure() -> None:
    files = [
        path
        for package in ("domain", "engine")
        for path in (ROOT / package).rglob("*.py")
        if path.name not in BUILD_TOOLS
    ]
    assert files
    offenders = {str(p): bad for p in files if (bad := imported_modules(p) & FORBIDDEN)}
    assert offenders == {}
