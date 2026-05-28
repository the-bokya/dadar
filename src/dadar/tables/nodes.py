from dadar.orm import ORM


class Nodes(ORM):
    name = "nodes"
    fields = {
        "node_id": "TEXT PRIMARY KEY",
        "http_port": "INTEGER NOT NULL",
        "rqlite_http_port": "INTEGER NOT NULL",
        "rqlite_raft_port": "INTEGER NOT NULL",
        # host = underlay/private IP peers use for raft + the cross-node HTTP
        # proxy + VXLAN endpoints. public_host/domain are the external ingress
        # (ssh jump server, Caddy TLS); nullable for single-host staging.
        "host": "TEXT NOT NULL DEFAULT '127.0.0.1'",
        "public_host": "TEXT",
        "domain": "TEXT",
        "first_seen_at": "TEXT NOT NULL",
    }
