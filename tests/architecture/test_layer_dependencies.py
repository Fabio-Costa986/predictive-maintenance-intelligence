"""Enforce the dependency rule of the hexagonal architecture (ADR-002).

Dependencies point inward:
    adapters / infrastructure  ->  application  ->  domain

* domain imports no framework and no outer layer.
* application imports no adapter, no infrastructure and no web/database framework.

The rules are checked statically (AST), so a layer that does not exist yet
simply has nothing to check; the self-tests below prove the checker works.
"""

import ast
from pathlib import Path

PACKAGE = "predictive_maintenance"
PACKAGE_ROOT = Path(__file__).resolve().parents[2] / "src" / PACKAGE

TECHNICAL_FRAMEWORKS = frozenset(
    {
        "fastapi",
        "starlette",
        "uvicorn",
        "pydantic_settings",
        "sqlalchemy",
        "alembic",
        "psycopg",
        "psycopg2",
        "paho",
        "mlflow",
    }
)
ML_FRAMEWORKS = frozenset({"sklearn", "torch", "pandas", "numpy"})

RULES: dict[str, frozenset[str]] = {
    "domain": TECHNICAL_FRAMEWORKS
    | ML_FRAMEWORKS
    | {
        f"{PACKAGE}.application",
        f"{PACKAGE}.infrastructure",
        f"{PACKAGE}.adapters",
        f"{PACKAGE}.ml",
        f"{PACKAGE}.main",
    },
    "application": TECHNICAL_FRAMEWORKS
    | {
        f"{PACKAGE}.infrastructure",
        f"{PACKAGE}.adapters",
        f"{PACKAGE}.main",
    },
}


def module_name(path: Path, root: Path) -> str:
    relative = path.relative_to(root.parent).with_suffix("")
    parts = list(relative.parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def imported_modules(path: Path, root: Path) -> set[str]:
    """Return the absolute names of every module imported by ``path``."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    current = module_name(path, root)
    is_package = path.name == "__init__.py"
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = current.split(".")
                drop = node.level - 1 if is_package else node.level
                base = base[: len(base) - drop] if drop else base
                prefix = ".".join(base)
                target = f"{prefix}.{node.module}" if node.module else prefix
            else:
                target = node.module or ""
            found.add(target)
            found.update(f"{target}.{alias.name}" for alias in node.names)
    return found


def is_forbidden(module: str, forbidden: frozenset[str]) -> bool:
    return any(module == f or module.startswith(f"{f}.") for f in forbidden)


def violations(root: Path, rules: dict[str, frozenset[str]]) -> list[str]:
    found: list[str] = []
    for layer, forbidden in rules.items():
        for path in sorted((root / layer).rglob("*.py")):
            for module in sorted(imported_modules(path, root)):
                if is_forbidden(module, forbidden):
                    location = path.relative_to(root.parent).as_posix()
                    found.append(f"{location}: '{layer}' must not import '{module}'")
    return found


def test_layers_respect_the_dependency_rule() -> None:
    assert violations(PACKAGE_ROOT, RULES) == []


# --- Self-tests: the checker must catch violations, or the rule above is empty.


def _write(root: Path, relative: str, source: str) -> None:
    file = root / relative
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(source, encoding="utf-8")


def test_checker_detects_framework_import_in_domain(tmp_path: Path) -> None:
    root = tmp_path / PACKAGE
    _write(root, "domain/equipment/entity.py", "from fastapi import FastAPI\n")

    assert violations(root, RULES) == [
        "predictive_maintenance/domain/equipment/entity.py: "
        "'domain' must not import 'fastapi'",
        "predictive_maintenance/domain/equipment/entity.py: "
        "'domain' must not import 'fastapi.FastAPI'",
    ]


def test_checker_resolves_relative_imports(tmp_path: Path) -> None:
    root = tmp_path / PACKAGE
    _write(root, "application/ingestion/use_case.py", "from ...adapters import api\n")

    result = violations(root, RULES)

    assert any("must not import 'predictive_maintenance.adapters'" in v for v in result)


def test_checker_allows_inward_dependencies(tmp_path: Path) -> None:
    root = tmp_path / PACKAGE
    _write(root, "domain/equipment/entity.py", "from dataclasses import dataclass\n")
    _write(
        root,
        "application/ingestion/use_case.py",
        "from predictive_maintenance.domain.equipment.entity import Equipment\n",
    )

    assert violations(root, RULES) == []
