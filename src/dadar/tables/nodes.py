from dadar.orm import ORM


class Nodes(ORM):
    name = "nodes"
    fields = {
        "node_id": "TEXT PRIMARY KEY",
        "http_port": "INTEGER NOT NULL",
        "rqlite_http_port": "INTEGER NOT NULL",
        "rqlite_raft_port": "INTEGER NOT NULL",
        "first_seen_at": "TEXT NOT NULL",
    }
