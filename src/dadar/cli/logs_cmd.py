import os
from pathlib import Path

import click


@click.command("logs")
@click.option("-f", "follow", is_flag=True, help="Follow")
def cmd(follow: bool) -> None:
    """Tail this node's logs."""
    logs_dir = Path.cwd() / "logs"
    if not logs_dir.exists():
        raise click.ClickException(f"{logs_dir} missing")
    files = sorted(str(p) for p in logs_dir.glob("*.log"))
    if not files:
        raise click.ClickException(f"no .log files in {logs_dir}")
    args = ["tail"] + (["-F"] if follow else ["-n", "200"]) + files
    os.execvp("tail", args)
