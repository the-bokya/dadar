"""Downstream apps register tables + routers via a `DadarApp` instance.

A downstream project's `pyproject.toml` points at the module that exports it:

    [tool.dadar]
    app = "myapp.app"           # importable; must export `app: DadarApp`
    tables_dir = "myapp/tables" # where `dadar table new` scaffolds

The `dadar` CLI calls `discover()` on startup, walks up from the cwd to find
the nearest `pyproject.toml`, imports the referenced module, and uses its
`app` attribute. No app = run with core-only (`Nodes` table, `/health`,
`/nodes`).
"""
import importlib
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import APIRouter

from dadar.orm import ORM


@dataclass
class DadarApp:
    tables: list[type[ORM]] = field(default_factory=list)
    routers: list[APIRouter] = field(default_factory=list)
    on_startup: list = field(default_factory=list)
    on_shutdown: list = field(default_factory=list)


def discover(start: Path) -> DadarApp:
    """Walk up from `start` looking for pyproject.toml with [tool.dadar].app."""
    pyproject = _find_pyproject(start)
    if pyproject is None:
        return DadarApp()
    cfg = tomllib.loads(pyproject.read_text()).get("tool", {}).get("dadar", {})
    app_ref = cfg.get("app")
    if not app_ref:
        return DadarApp()
    module = importlib.import_module(app_ref)
    return getattr(module, "app")


def tables_dir(start: Path) -> Path | None:
    """Resolve [tool.dadar].tables_dir relative to its pyproject.toml."""
    pyproject = _find_pyproject(start)
    if pyproject is None:
        return None
    cfg = tomllib.loads(pyproject.read_text()).get("tool", {}).get("dadar", {})
    rel = cfg.get("tables_dir")
    return (pyproject.parent / rel).resolve() if rel else None


def _find_pyproject(start: Path) -> Path | None:
    for d in [start, *start.parents]:
        candidate = d / "pyproject.toml"
        if candidate.exists():
            return candidate
    return None
