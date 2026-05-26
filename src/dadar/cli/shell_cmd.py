import os
from pathlib import Path

import click

from dadar.cli._cfg import load_cfg
from dadar.node import rqlite_proc


@click.command("shell")
def cmd() -> None:
    """Open the rqlite interactive shell against this node."""
    cfg = load_cfg(Path.cwd())
    rqlite_bin = rqlite_proc.binary_path().parent / "rqlite"
    if not rqlite_bin.exists():
        raise click.ClickException(f"rqlite client not found at {rqlite_bin}")
    os.execvp(str(rqlite_bin), [
        str(rqlite_bin),
        "-H", "127.0.0.1",
        "-p", str(cfg.rqlite_http_port),
    ])
