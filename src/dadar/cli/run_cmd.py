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
    from dadar.app import discover
    from dadar.node import supervisor
    import uvicorn

    user_app = discover(cfg.folder)
    running = supervisor.start(cfg, user_app=user_app)
    _write_pid(cfg.folder, os.getpid())
    extras = f" + {len(user_app.tables)} table(s), {len(user_app.routers)} router(s)" if user_app.tables or user_app.routers else ""
    click.echo(f"node {running.node_id} → rqlite :{cfg.rqlite_http_port} / api :{cfg.http_port}{extras}")

    app = build(
        running.client, running.node_id,
        user_routers=user_app.routers,
        on_startup=user_app.on_startup,
        on_shutdown=user_app.on_shutdown,
    )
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
