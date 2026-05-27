from pathlib import Path

import click

from dadar.cli._cfg import load_cfg
from dadar.orm import Client


@click.command("list")
def cmd() -> None:
    """List every table that exists in the cluster (from sqlite_master)."""
    cfg = load_cfg(Path.cwd())
    client = Client(cfg.rqlite_url)
    try:
        rows = client.query(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
    finally:
        client.close()
    for r in rows:
        click.echo(r["name"])
