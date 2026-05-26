import os
import signal
from pathlib import Path

import click


@click.command("stop")
def cmd() -> None:
    """Kill the dadar process running for this folder."""
    pid_file = Path.cwd() / "logs" / "dadar.pid"
    if not pid_file.exists():
        raise click.ClickException("no logs/dadar.pid — is anything running?")
    pid = int(pid_file.read_text().strip())
    try:
        os.kill(pid, signal.SIGTERM)
        click.echo(f"sent SIGTERM to {pid}")
    except ProcessLookupError:
        click.echo(f"process {pid} not running; clearing stale pidfile")
    pid_file.unlink(missing_ok=True)
