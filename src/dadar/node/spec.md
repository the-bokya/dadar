# node/

A node is one Dadar instance: rqlited + FastAPI for one folder on disk.

## What's here

- `identity.py` — read or mint `.node_id` (UUIDv4) in the node folder.
- `rqlite_proc.py` — launch `rqlited` as a subprocess with the right flags; helper to wait for its HTTP port to answer. When `cfg.is_routable` (host is not loopback), it binds `0.0.0.0` and advertises the node's private IP via `-http-adv-addr`/`-raft-adv-addr` so peers across the network reach raft at a routable address. Single-host (host `127.0.0.1`) binds loopback with no advertise flags — unchanged.
- `bootstrap.py` — once rqlite is up: `CREATE TABLE IF NOT EXISTS` for every table in `dadar.tables.ALL`, upsert this node's row in `nodes`.
- `supervisor.py` — orchestrates the above for `dadar run`. Owns subprocess lifecycle.

## Lifecycle (called by `dadar run`)

```
identity.read_or_mint(folder)         # → node_id
rqlite_proc.start(cfg)                # → subprocess.Popen
rqlite_proc.wait_for_ready(cfg)       # blocks until /status answers
bootstrap.ensure_tables(client)
bootstrap.register_self(client, node_id, cfg)
# now hand `client` to FastAPI
```

`supervisor` exposes `start(cfg) -> (proc, client, node_id)` and `stop(proc)`.

## Why not threads / async

rqlited is a black-box external process. Treat it as such: subprocess, signals, no in-process magic.
