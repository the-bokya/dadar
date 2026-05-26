# Dadar

FastAPI + rqlite. One raft cluster, many local nodes, one tight ORM.

Named after Dadar local station in Mumbai — handles a lot of distributed traffic.

## Quick start

```sh
uv sync
scripts/install_rqlite.sh
uv run dadar stage 3        # 3-node cluster on localhost in ./stage/
```

That spins up three nodes (FastAPI on 8001/8002/8003, rqlite on 4001..4006) all joined into one raft cluster, with the `nodes` and `items` tables already created. Hit any node:

```sh
curl localhost:8001/health
curl localhost:8001/nodes
curl -XPOST localhost:8002/items -d '{"title":"milk","qty":2}' -H 'content-type: application/json'
curl localhost:8003/items                 # reads see the write
```

## Manual single-node

```sh
mkdir n1 && cd n1
uv run dadar init
uv run dadar run --bootstrap
```

To add another node:

```sh
mkdir n2 && cd n2
uv run dadar init --http-port 8002 --rqlite-http-port 4003 --rqlite-raft-port 4004
uv run dadar run --join 127.0.0.1:4002   # raft port of node1
```

See `CLAUDE.md` for architecture, `smell.md` for coding style, and each directory's `spec.md` for local docs.
