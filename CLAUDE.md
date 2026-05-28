# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Dadar is a **framework**: a FastAPI app backed by an rqlite raft cluster.
Downstream projects depend on it as a library, declare their tables and
routers via a small `DadarApp` object, and run the bundled `dadar` CLI
unchanged. Every Dadar **node** is a single OS process tree that supervises:
1. An `rqlited` subprocess (rqlite's daemon) — joins one shared raft cluster
2. A `uvicorn` FastAPI app that talks to the **local** rqlite over HTTP

Core (this repo) ships: the ORM, the rqlite supervisor, the bootstrap, the
core API (`/health`, `/nodes`), the `nodes` table, and the `dadar` CLI.

Downstream (your app) ships: domain tables, domain routers, and a small
`app.py` exporting `app = DadarApp(tables=[...], routers=[...])`. Wired
together via `[tool.dadar]` in the downstream `pyproject.toml`. See
`examples/widgets/` for a complete reference.

Named after Dadar station in Mumbai (handles a lot of distributed traffic). Take the naming seriously.

## Coding style

`smell.md` at the repo root is the authoritative style guide. Read it before writing code. Highlights:

- Functions ≤ 12 lines. If it grows, split.
- **File-per-action.** Prefer `src/dadar/orm/docs/insert.py:run()` over a fat `docs.py` with many methods. Each meaningful action gets its own file.
- No magic. Dumb logic wins. No clever metaclasses, no decorator soup.
- Decouple. DB API never lives next to business logic.
- Each directory must contain its own `spec.md` that could rebuild the directory from scratch if the code disappeared.
- Tests are written alongside functions and kept green at every step.

## Commands

All commands assume you've run `uv sync` once at the repo root.

| Command | What it does |
|---|---|
| `uv run dadar init [--host IP] [--public-host IP] [--domain NAME]` | Initialize a node folder in the current directory (writes `.node_id`, `config.toml`, creates `rqlite-data/`, `logs/`). `--host` is the underlay/private IP this node advertises (default `127.0.0.1`); `--public-host`/`--domain` describe external ingress and land in the `nodes` registry. |
| `uv run dadar run [--bootstrap | --join <host:raft_port>] [--http-port N] [--rqlite-http-port N] [--rqlite-raft-port N] [--host IP]` | Supervise rqlite + FastAPI for **this** node folder. `--bootstrap` for the first node; `--join` for the rest. Note: rqlite v10's `-join` wants the **raft** address (`host:raft_port`), not the HTTP one. uvicorn binds `--host` (loopback single-host; private IP on bare metal). |
| `uv run dadar status` | Show node_id, leader, peers, last raft index for the current folder |
| `uv run dadar shell` | Open an interactive rqlite shell against this node |
| `uv run dadar stop` | Kill the running processes for this folder |
| `uv run dadar logs [-f]` | Tail rqlite + api logs from `logs/` |
| `uv run dadar stage <n>` | Create `./stage/node{1..n}/` and start an n-node cluster on localhost |
| `uv run dadar test` | Run the test suite (`pytest -x`) |
| `pytest tests/test_orm_docs.py::test_insert_then_get` | Run a single test |

`scripts/install_rqlite.sh` downloads the pinned `rqlited` binary into `./bin/` — `dadar init` calls this on first run if `./bin/rqlited` is missing.

## Architecture map

```
src/dadar/
├── app.py      # `DadarApp` (downstream contract) + pyproject discovery
├── cli/        # `dadar` subcommands, one file per command
├── orm/        # ORM over rqlite — client, types, ddl, docs/{get,insert,update,delete,...}
├── node/       # node identity (.node_id), rqlite subprocess supervisor, on-boot bootstrap
├── api/        # core FastAPI app factory + routers (health, nodes); accepts user_routers
├── tables/     # CORE = [Nodes]. Downstream tables live in downstream packages.
└── config.py   # load `config.toml` from the node folder

examples/widgets/    # reference downstream app — tables, routers, app.py
```

The **ORM** is the load-bearing piece. A table is a class:

```python
class Items(ORM):
    name = "items"
    fields = {"id": "INTEGER PRIMARY KEY", "title": "TEXT", "qty": "INTEGER"}

items = Items(client)
items.create_table()
items.docs.insert({"title": "milk", "qty": 2})
items.docs.get(where={"title": "milk"})           # one row -> Items instance
items.docs.get_all(where={"qty": 2})              # many rows -> list[Items]
items.docs.get_all(sort_by="qty", ascending=False)  # ordered read -> list[Items]
items.docs.get_all(limit=20, offset=40)           # paged read -> list[Items]
items.docs.update(where={"title": "milk"}, set={"qty": 5})
items.docs.delete(where={"title": "milk"})
items.docs.insert_bulk([{...}, {...}])
items.drop_table()
```

`where=` and `set=` are equality-only dicts. No fancy operators — keep the surface tight. Bypass to raw SQL when you need more (`client.execute(sql, params)`).

### Node lifecycle (`dadar run`)

1. Read or generate `.node_id` (UUIDv4)
2. Read `config.toml` (ports, peers)
3. `fork` rqlited as a subprocess, wait until its HTTP port answers
4. Run on-boot bootstrap: `CREATE TABLE IF NOT EXISTS` for every registered table, upsert this node into `nodes`
5. Start uvicorn against the ORM client pointed at local rqlite
6. Catch SIGINT/SIGTERM, shut down uvicorn, then rqlited, in order

### Downstream app contract

A downstream project's `pyproject.toml` contains:

```toml
[tool.dadar]
app = "myapp.app"            # importable module exporting `app: DadarApp`
tables_dir = "myapp/tables"  # where `dadar table new` scaffolds
```

`dadar run` walks up from the node folder, finds the pyproject, imports the
module, and uses its `app` symbol. `bootstrap.ensure_tables(client,
app.tables)` runs CORE + downstream tables. `api.build(client, node_id,
user_routers=app.routers)` mounts core + downstream routers.

If no `[tool.dadar].app` is reachable, dadar runs with CORE only (`/health`,
`/nodes`, `nodes` table). Useful for trying dadar standalone, not for
production.

### One-shot install (dadar contributor)

```
git clone <repo> && cd dadar
uv sync
scripts/install_rqlite.sh    # idempotent
cd examples/widgets && uv sync && uv run dadar stage 3
```

For your own app, see `instructions.md` "Building your own app on top of Dadar".

## Gotchas

- rqlite binds **two** ports per node: HTTP (e.g. 4001) and raft (e.g. 4002). The FastAPI app binds a third (e.g. 8000). `dadar stage` picks non-colliding triplets per node.
- **Cross-machine:** each node carries a `host` (underlay/private IP). When it's not loopback, rqlite binds `0.0.0.0` and *advertises* `host` (so peers reach raft at a routable address), and uvicorn binds `host`. The local FastAPI→rqlite client always uses loopback regardless. `host`/`public_host`/`domain` are persisted in the `nodes` table, so the cluster is self-describing (downstream proxies and ssh-jump tooling resolve a node's address from there). Single-host staging leaves `host=127.0.0.1` and behaves exactly as before.
- `.node_id` must live in the **node folder**, not the repo. Each node folder is its own runtime instance even though the source code is shared.
- rqlite is **eventually consistent for reads against followers** by default. The ORM uses `level=strong` for reads where a stale answer would be a bug (e.g. the `nodes` table). Document any deviation per call site.
- Don't mock rqlite in tests. Spin up a real `rqlited` against a temp dir — the protocol is the contract.
