from pathlib import Path

import click

import dadar.tables as tables_pkg
from dadar.app import tables_dir

TEMPLATE = '''from dadar.orm import ORM


class {cls}(ORM):
    name = "{name}"
    fields = {{
        "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
        # add your columns here, e.g. "title": "TEXT NOT NULL",
    }}
'''


@click.command("new")
@click.argument("name")
def cmd(name: str) -> None:
    """Scaffold a new table file.

    Writes to `[tool.dadar].tables_dir` from the nearest pyproject.toml. Falls
    back to dadar's own `src/dadar/tables/` when run from dadar's checkout
    without a downstream pyproject.
    """
    _validate(name)
    target_dir = tables_dir(Path.cwd()) or Path(tables_pkg.__path__[0])
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{name}.py"
    if target.exists():
        raise click.ClickException(f"{target} already exists")
    target.write_text(TEMPLATE.format(cls=_pascal(name), name=name))
    click.echo(f"created {target}")
    click.echo(f"register it in your DadarApp.tables list, then `dadar run`")


def _validate(name: str) -> None:
    if not name.isidentifier() or name.startswith("_"):
        raise click.ClickException(f"'{name}' is not a valid table name")


def _pascal(name: str) -> str:
    return "".join(part.capitalize() for part in name.split("_"))
