# tables/

Core tables shipped with dadar. Downstream apps put their own tables in
their own package and register them via `DadarApp` (see `dadar/app.py`).

- `nodes.py` — `Nodes` table: cluster registry. Required. Columns: `node_id`
  (PK), `http_port`, `rqlite_http_port`, `rqlite_raft_port`, `host`
  (underlay/private IP peers use for raft + the cross-node HTTP proxy + VXLAN;
  defaults to `127.0.0.1`), `public_host` + `domain` (external ingress, both
  nullable), `first_seen_at`. Written by `node.bootstrap.register_self` from
  the node's `NodeConfig`.
- `__init__.py` — exports `CORE = [Nodes]`. Used by `bootstrap.ensure_tables`
  as the default when no downstream app is configured.

Do not add demo or domain tables here. Put them in a downstream project, or in
`examples/widgets/` if you want to ship a reference app.
