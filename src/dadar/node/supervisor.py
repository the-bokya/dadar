from dataclasses import dataclass
from subprocess import Popen

from dadar.app import DadarApp
from dadar.config import NodeConfig
from dadar.node import bootstrap, identity, rqlite_proc
from dadar.orm import Client


@dataclass
class Running:
    node_id: str
    rqlite: Popen
    client: Client
    user_app: DadarApp


def start(cfg: NodeConfig, user_app: DadarApp | None = None) -> Running:
    user_app = user_app or DadarApp()
    node_id = identity.read_or_mint(cfg.folder)
    proc = rqlite_proc.start(cfg, node_id)
    try:
        rqlite_proc.wait_for_ready(cfg)
        client = Client(cfg.rqlite_url)
        bootstrap.ensure_tables(client, user_app.tables)
        bootstrap.register_self(client, node_id, cfg)
    except Exception:
        rqlite_proc.stop(proc)
        raise
    return Running(node_id=node_id, rqlite=proc, client=client, user_app=user_app)


def stop(running: Running) -> None:
    running.client.close()
    rqlite_proc.stop(running.rqlite)
