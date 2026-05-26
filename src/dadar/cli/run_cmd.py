import os
from pathlib import Path

import click

from dadar.cli._cfg import load_cfg


@click.command("run")
@click.option("--bootstrap", is_flag=True, help="Bootstrap a new raft cluster")
@click.option("--join", "join", default=None, help="Join an existing rqlite node URL")
@click.option("--http-port", type=int, default=None)
@click.option("--rqlite-http-port", type=int, default=None)
@click.option("--rqlite-raft-port", type=int, default=None)
def cmd(bootstrap, join, http_port, rqlite_http_port, rqlite_raft_port) -> None:
    """Supervise rqlited + FastAPI for the current node folder."""
    cfg = load_cfg(Path.cwd(), overrides={
        "http_port": http_port,
        "rqlite_http_port": rqlite_http_port,
        "rqlite_raft_port": rqlite_raft_port,
        "join": join,
        "bootstrap": bootstrap,
    })
    _run(cfg)


def _run(cfg) -> None:
    from dadar.api import build
    from dadar.node import supervisor
    import uvicorn

    running = supervisor.start(cfg)
    _write_pid(cfg.folder, os.getpid())
    click.echo(f"node {running.node_id} → rqlite :{cfg.rqlite_http_port} / api :{cfg.http_port}")

    app = build(running.client, running.node_id)
    try:
        uvicorn.run(app, host="127.0.0.1", port=cfg.http_port, log_config=None)
    finally:
        supervisor.stop(running)
        _clear_pid(cfg.folder)


def _write_pid(folder: Path, pid: int) -> None:
    (folder / "logs").mkdir(exist_ok=True)
    (folder / "logs" / "dadar.pid").write_text(str(pid))


def _clear_pid(folder: Path) -> None:
    pid_file = folder / "logs" / "dadar.pid"
    if pid_file.exists():
        pid_file.unlink()
