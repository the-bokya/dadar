import shutil
import subprocess
import time
from pathlib import Path

import click

from dadar.config import save


@click.command("stage")
@click.argument("n", type=int)
@click.option("--root", default="stage", help="Subdir to drop node folders into")
@click.option("--base-http", default=8001)
@click.option("--base-rqlite-http", default=4001)
@click.option("--base-rqlite-raft", default=4002)
def cmd(n, root, base_http, base_rqlite_http, base_rqlite_raft) -> None:
    """Spin up n nodes in ./stage/ — one bootstrap, the rest join."""
    if n < 1:
        raise click.ClickException("n must be ≥ 1")
    stage = Path.cwd() / root
    stage.mkdir(exist_ok=True)
    nodes = [_prepare(stage, i, base_http, base_rqlite_http, base_rqlite_raft) for i in range(1, n + 1)]
    _launch(nodes)


def _prepare(stage: Path, i: int, base_http: int, base_http_q: int, base_raft: int) -> dict:
    folder = stage / f"node{i}"
    folder.mkdir(exist_ok=True)
    (folder / "rqlite-data").mkdir(exist_ok=True)
    (folder / "logs").mkdir(exist_ok=True)
    cfg = {
        "http_port": base_http + (i - 1),
        "rqlite_http_port": base_http_q + (i - 1) * 2,
        "rqlite_raft_port": base_raft + (i - 1) * 2,
    }
    save(folder, cfg)
    return {"folder": folder, "i": i, **cfg}


def _launch(nodes: list[dict]) -> None:
    join_addr = f"127.0.0.1:{nodes[0]['rqlite_raft_port']}"
    if shutil.which("tmux"):
        _launch_tmux(nodes, join_addr)
    else:
        _launch_nohup(nodes, join_addr)


def _cmd_for(node: dict, join_addr: str) -> list[str]:
    args = ["uv", "run", "dadar", "run"]
    if node["i"] > 1:
        args += ["--join", join_addr]
    return args


def _launch_tmux(nodes: list[dict], join_addr: str) -> None:
    session = "dadar-stage"
    subprocess.run(["tmux", "kill-session", "-t", session], check=False, capture_output=True)
    first = nodes[0]
    subprocess.run(["tmux", "new-session", "-d", "-s", session, "-c", str(first["folder"]),
                    " ".join(_cmd_for(first, join_addr))], check=True)
    time.sleep(2)  # let leader come up before joiners attempt to join
    for node in nodes[1:]:
        subprocess.run(["tmux", "split-window", "-t", session, "-c", str(node["folder"]),
                        " ".join(_cmd_for(node, join_addr))], check=True)
        subprocess.run(["tmux", "select-layout", "-t", session, "tiled"], check=True)
    click.echo(f"attached with: tmux attach -t {session}")


def _launch_nohup(nodes: list[dict], join_addr: str) -> None:
    pids = []
    for node in nodes:
        log = (node["folder"] / "logs" / "dadar.out").open("a")
        proc = subprocess.Popen(_cmd_for(node, join_addr), cwd=node["folder"],
                                stdout=log, stderr=subprocess.STDOUT)
        pids.append((node["i"], proc.pid, node["folder"]))
        if node["i"] == 1:
            time.sleep(2)
    for i, pid, folder in pids:
        click.echo(f"node{i} pid={pid} folder={folder}")
    click.echo("logs: tail -F stage/node*/logs/*.log")
