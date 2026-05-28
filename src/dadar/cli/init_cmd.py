import subprocess
from pathlib import Path

import click

from dadar.config import save
from dadar.node import identity, rqlite_proc

DEFAULTS = {
    "http_port": 8000,
    "rqlite_http_port": 4001,
    "rqlite_raft_port": 4002,
}


@click.command("init")
@click.option("--http-port", type=int, default=DEFAULTS["http_port"])
@click.option("--rqlite-http-port", type=int, default=DEFAULTS["rqlite_http_port"])
@click.option("--rqlite-raft-port", type=int, default=DEFAULTS["rqlite_raft_port"])
@click.option("--host", default="127.0.0.1", help="Underlay/private IP advertised to peers")
@click.option("--public-host", default=None, help="Public IPv4 (ssh jump / external ingress)")
@click.option("--domain", default=None, help="Public domain name (TLS via Caddy)")
def cmd(http_port: int, rqlite_http_port: int, rqlite_raft_port: int,
        host: str, public_host: str | None, domain: str | None) -> None:
    """Initialize current directory as a Dadar node folder."""
    _ensure_rqlited()
    folder = Path.cwd()
    (folder / "rqlite-data").mkdir(exist_ok=True)
    (folder / "logs").mkdir(exist_ok=True)
    node_id = identity.read_or_mint(folder)
    save(folder, {
        "http_port": http_port,
        "rqlite_http_port": rqlite_http_port,
        "rqlite_raft_port": rqlite_raft_port,
        "host": host,
        "public_host": public_host,
        "domain": domain,
    })
    click.echo(f"initialized node {node_id} in {folder} (host={host})")


def _ensure_rqlited() -> None:
    try:
        rqlite_proc.binary_path()
        return
    except FileNotFoundError:
        pass
    repo = Path(__file__).resolve().parents[3]
    script = repo / "scripts" / "install_rqlite.sh"
    click.echo("rqlited missing — installing")
    subprocess.run([str(script)], check=True)
