from pathlib import Path

import click

from dadar.cli._cfg import load_cfg
from dadar.orm import Client


@click.command("drop")
@click.argument("name")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation")
def cmd(name: str, yes: bool) -> None:
    """DROP TABLE <name> against the local rqlite node (replicates cluster-wide)."""
    if not yes:
        click.confirm(f"Drop table '{name}' from the cluster?", abort=True)
    cfg = load_cfg(Path.cwd())
    client = Client(cfg.rqlite_url)
    try:
        client.execute(f"DROP TABLE IF EXISTS {name}")
    finally:
        client.close()
    click.echo(f"dropped {name}")
