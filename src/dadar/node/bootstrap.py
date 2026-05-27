from datetime import datetime, timezone

from dadar.config import NodeConfig
from dadar.orm import ORM, Client
from dadar.tables import CORE, Nodes


def ensure_tables(client: Client, tables: list[type[ORM]] | None = None) -> None:
    """Create every table in `CORE` plus any extras the downstream app declares."""
    for table_cls in CORE + (tables or []):
        table_cls(client).create_table()


def register_self(client: Client, node_id: str, cfg: NodeConfig) -> None:
    nodes = Nodes(client)
    if nodes.docs.get(where={"node_id": node_id}) is not None:
        nodes.docs.update(
            where={"node_id": node_id},
            set={
                "http_port": cfg.http_port,
                "rqlite_http_port": cfg.rqlite_http_port,
                "rqlite_raft_port": cfg.rqlite_raft_port,
            },
        )
        return
    nodes.docs.insert({
        "node_id": node_id,
        "http_port": cfg.http_port,
        "rqlite_http_port": cfg.rqlite_http_port,
        "rqlite_raft_port": cfg.rqlite_raft_port,
        "first_seen_at": datetime.now(timezone.utc).isoformat(),
    })
