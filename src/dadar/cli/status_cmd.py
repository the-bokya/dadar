import json
from pathlib import Path

import click
import httpx

from dadar.cli._cfg import load_cfg
from dadar.node import identity


@click.command("status")
def cmd() -> None:
    """Show node identity and rqlite cluster state."""
    folder = Path.cwd()
    node_id = identity.read(folder)
    if node_id is None:
        raise click.ClickException("no .node_id — run `dadar init` first")
    cfg = load_cfg(folder)
    try:
        r = httpx.get(f"{cfg.rqlite_url}/status", timeout=2.0)
        rqlite_status = r.json()
    except httpx.HTTPError as e:
        rqlite_status = {"error": str(e)}
    click.echo(json.dumps({
        "node_id": node_id,
        "folder": str(folder),
        "host": cfg.host,
        "public_host": cfg.public_host,
        "domain": cfg.domain,
        "ports": {
            "http": cfg.http_port,
            "rqlite_http": cfg.rqlite_http_port,
            "rqlite_raft": cfg.rqlite_raft_port,
        },
        "rqlite": _summarise(rqlite_status),
    }, indent=2))


def _summarise(s: dict) -> dict:
    if "error" in s:
        return s
    store = s.get("store", {})
    return {
        "leader": store.get("leader"),
        "raft": store.get("raft", {}).get("state"),
        "applied_index": store.get("raft", {}).get("applied_index"),
        "nodes": store.get("nodes"),
    }
