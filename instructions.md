# Dadar — developer guide

A walkthrough for anyone picking up Dadar for the first time. By the end you'll have a 3-node cluster running locally, you'll know how to add tables and endpoints, and you'll know every `dadar` command.

If you only have 60 seconds, jump to [Quickstart](#quickstart).

---

## What is Dadar?

A FastAPI app backed by an [rqlite](https://rqlite.io) raft cluster. Every Dadar **node** is one OS process tree:

```
                   ┌──────────────────────┐
                   │  Dadar node (folder) │
                   │                      │
   HTTP clients ──▶│  FastAPI (uvicorn)   │
                   │       │              │
                   │       ▼              │
                   │   ORM (Python)       │
                   │       │              │
                   │       ▼  http        │
                   │   rqlited  ◀───────────────────▶ rqlited (other node)
                   │       │                          raft replication
                   │       ▼  raft
                   │   rqlite-data/               (sqlite files + raft log)
                   └──────────────────────┘
```

- The FastAPI app only talks to its **local** rqlite over HTTP — never directly to a peer.
- rqlite handles replication across the cluster via raft.
- A **node folder** holds the runtime state (`.node_id`, `config.toml`, `rqlite-data/`, `logs/`). Source code is shared across all nodes — only state lives in the folder.

Named after Dadar local station in Mumbai, which handles a lot of distributed traffic.

---

## Quickstart

Prereqs: `uv`, `bash`, `curl`. Optional but recommended: `tmux`.

The fastest way to see Dadar end-to-end is to run the bundled reference app
(`examples/widgets/`):

```sh
git clone <this repo> && cd dadar
uv sync
scripts/install_rqlite.sh                  # downloads rqlited v10.1.0 into ./bin/

cd examples/widgets
uv sync
uv run dadar stage 3                       # 3-node cluster in ./stage/
```

If `tmux` is installed you'll see `attached with: tmux attach -t dadar-stage`.
Otherwise nodes run in the background with logs at `stage/nodeN/logs/`.

In another terminal:

```sh
curl localhost:8001/health
curl localhost:8001/nodes
curl -XPOST localhost:8002/items -H 'content-type: application/json' -d '{"title":"milk","qty":2}'
curl localhost:8003/items                  # the write replicated through raft
```

Tear it down: `tmux kill-session -t dadar-stage` (or `pkill -f rqlited` if no tmux).

The `/items` endpoint and the `items` table come from the **widgets app**, not
from dadar core. Dadar core only ships `/health`, `/nodes`, and the `nodes`
table — everything else is downstream.

---

## How a node boots

Reading [`src/dadar/node/supervisor.py`](src/dadar/node/supervisor.py) top-to-bottom:

1. **Identity** — `identity.read_or_mint(folder)` reads `.node_id` or creates a UUIDv4 if missing.
2. **rqlite** — `rqlite_proc.start(cfg, node_id)` fork-execs `bin/rqlited` with the configured ports and data dir. Stdout/stderr go to `logs/rqlited.log`.
3. **Readiness** — `rqlite_proc.wait_for_ready(cfg)` polls `/readyz` (not `/status` — that's a footgun, see below) until the node has elected/joined a leader.
4. **Bootstrap** — `bootstrap.ensure_tables(client)` runs `CREATE TABLE IF NOT EXISTS` for every ORM subclass found under `src/dadar/tables/` (auto-discovered).
5. **Self-register** — `bootstrap.register_self(client, node_id, cfg)` upserts this node's row in the `nodes` table.
6. **API** — `dadar.api.build(client, node_id)` returns a `FastAPI` app with the client stashed on `app.state`. `uvicorn.run(...)` blocks.
7. **Shutdown** — on Ctrl-C or SIGTERM, uvicorn unwinds, the `finally` block calls `supervisor.stop(running)` which closes the HTTP client and terminates rqlited.

Two nodes form a cluster by passing `--join <leader_raft_host:port>`. The bootstrap node uses neither flag (rqlite auto-bootstraps a single-node cluster).

---

## The ORM, in one screen

A table is a small class. Two attributes: `name` and `fields` (column → SQLite DDL fragment).

```python
from dadar.orm import ORM

class Items(ORM):
    name = "items"
    fields = {
        "id":    "INTEGER PRIMARY KEY AUTOINCREMENT",
        "title": "TEXT NOT NULL",
        "qty":   "INTEGER NOT NULL DEFAULT 0",
    }

items = Items(client)
items.create_table()
items.drop_table()

# .docs accessor — six methods, no surprises
items.docs.insert({"title": "milk", "qty": 2})            # → new row id
items.docs.insert_bulk([{"title": "a"}, {"title": "b"}])  # → [ids]
items.docs.get(where={"id": 1})                           # → Items instance | None
items.docs.get_all(where={"qty": 2})                      # → list[Items]
items.docs.get_all()                                      # → list[Items]
items.docs.get_all(sort_by="qty", ascending=False)        # → list[Items] (ordered)
items.docs.get_all(limit=20, offset=40)                   # → list[Items] (paged)
items.docs.update(where={"id": 1}, set={"qty": 9})        # → rows_affected
items.docs.delete(where={"id": 1})                        # → rows_affected
```

**Where this stops**: `where=` and `set=` are equality-only. Need `IN`, `LIKE`, joins, range filters? Drop to raw SQL:

```python
client.query("SELECT * FROM items WHERE qty BETWEEN ? AND ?", [1, 10])
client.execute("DELETE FROM items WHERE created_at < ?", ["2026-01-01"])
```

This is intentional. The ORM covers ~90% of CRUD in three small files. Anything fancier doesn't belong here — write SQL.

---

## Building your own app on top of Dadar

Dadar is a **framework**, not a monolithic project. Your domain app lives in
its own package, depends on `dadar`, and declares its tables + routers via a
small `DadarApp` object. The `dadar` CLI does the rest — supervises rqlite,
mounts your routers, creates your tables on boot, replicates everything via
raft.

`examples/widgets/` is a complete reference. Read its `README.md` and copy the
layout.

### The contract

Your package's `pyproject.toml` tells `dadar` two things:

```toml
[tool.dadar]
app = "yourpackage.app"          # importable module that exports `app: DadarApp`
tables_dir = "yourpackage/tables" # where `dadar table new` scaffolds
```

Your `yourpackage/app.py` exports `app`:

```python
from dadar.app import DadarApp
from yourpackage.routers import widgets_router, orders_router
from yourpackage.tables import Widgets, Orders

app = DadarApp(
    tables=[Widgets, Orders],
    routers=[widgets_router, orders_router],
)
```

That's it. Run `dadar run` from inside a node folder anywhere under your
project root; it walks up, finds `pyproject.toml`, imports `yourpackage.app`,
and uses it.

### Minimal new-project recipe

```sh
mkdir myapp && cd myapp
uv init --package myapp
uv add --editable ../dadar          # see "Distribution" below for alternatives
mkdir -p myapp/tables myapp/routers
```

Add to `pyproject.toml`:

```toml
[tool.dadar]
app = "myapp.app"
tables_dir = "myapp/tables"
```

Scaffold a table:

```sh
uv run dadar table new widgets       # writes myapp/tables/widgets.py
```

Edit `myapp/tables/widgets.py` to add real columns, write
`myapp/routers/widgets.py` (copy from `examples/widgets/widgets/routers/items.py`),
and create `myapp/app.py` that exports `app = DadarApp(...)`.

Then:

```sh
uv run dadar stage 3                 # 3-node cluster, your tables, your routers
```

### What you do *not* have to write

- The CLI (`dadar run`, `dadar stage`, `dadar status`, `dadar shell`, ...).
- The rqlite supervisor / readiness wait.
- The bootstrap (`CREATE TABLE IF NOT EXISTS`, self-registration in `nodes`).
- The FastAPI app factory, `/health`, `/nodes`, the `Depends(get_client)` plumbing.
- The ORM.

You write only your domain tables, your routers, and the small `app.py` that
wires them together.

---

## Adding a table to an existing app

Three approaches, easiest first.

### A. CLI scaffold (preferred)

From inside your project root (anywhere a `pyproject.toml` with `[tool.dadar]`
is reachable upward):

```sh
uv run dadar table new widgets
# created /path/to/myapp/tables/widgets.py
```

Open the file, fill in the columns. Then add the class to your
`DadarApp.tables` list (`myapp/app.py`). Restart any one node — bootstrap
issues `CREATE TABLE IF NOT EXISTS` and raft replicates cluster-wide.

### B. Hand-write the file

Create `myapp/tables/<name>.py` with a class inheriting `ORM`, add it to
`DadarApp.tables`. The CLI scaffold is just a thin shortcut.

### C. Ad-hoc DDL (rarely needed)

For one-off tables not part of the codebase:

```python
client.execute("CREATE TABLE IF NOT EXISTS scratch (k TEXT PRIMARY KEY, v TEXT)")
```

Same for schema migrations (`ALTER TABLE`). There is no migration framework —
write the DDL where it belongs.

### Dropping a table

```sh
uv run dadar table drop widgets        # prompts for confirmation
uv run dadar table drop widgets -y     # skip the prompt
```

`DROP TABLE IF EXISTS` against the local node, replicated cluster-wide. Your
model file is left alone — delete it (and remove it from `DadarApp.tables`)
yourself if you don't want it recreated on the next `dadar run`.

---

## Adding an endpoint to an existing app

Routers live in your package's `routers/` directory. One file per resource.

1. Create `myapp/routers/widgets.py`:

```python
from fastapi import APIRouter, Depends, HTTPException

from dadar.api.deps import get_client
from dadar.orm import Client

from myapp.tables import Widgets

router = APIRouter(prefix="/widgets")

@router.get("")
def list_widgets(client: Client = Depends(get_client)) -> list[dict]:
    return [w.__dict__ for w in Widgets(client).docs.get_all()]

@router.post("", status_code=201)
def create_widget(body: dict, client: Client = Depends(get_client)) -> dict:
    new_id = Widgets(client).docs.insert(body)
    return {"id": new_id, **body}
```

2. Add it to your `DadarApp.routers` list in `myapp/app.py`:

```python
from myapp.routers.widgets import router as widgets_router

app = DadarApp(tables=[Widgets], routers=[widgets_router])
```

3. Restart a node. The new endpoint is live on every node in the cluster.

**Conventions**: router files contain HTTP plumbing only. No SQL. They call
into ORM models from your `tables/` package. If you need a query the ORM
can't express, use `client.query(...)` inline. `dadar.api.deps.get_client`
and `dadar.api.deps.get_node_id` are stable for downstream use.

---

## Complete `dadar` CLI reference

Run any command from inside a **node folder** (a directory containing `config.toml`), except `init` and `stage` which create node folders.

### Lifecycle

| Command | Description |
|---|---|
| `dadar init [--http-port N] [--rqlite-http-port N] [--rqlite-raft-port N]` | Initialize the **current directory** as a node folder. Writes `.node_id` (UUID), `config.toml`, creates `rqlite-data/` and `logs/`. Runs `scripts/install_rqlite.sh` if `bin/rqlited` is missing. Idempotent. |
| `dadar run [--bootstrap | --join <host:raft_port>] [--http-port N] [--rqlite-http-port N] [--rqlite-raft-port N]` | Supervise rqlited + uvicorn for this folder. Writes `logs/dadar.pid`. Ctrl-C shuts both down cleanly. **Note**: rqlite v10's `-join` wants the raft port, not the HTTP port. CLI flags override `config.toml`. |
| `dadar stop` | Read `logs/dadar.pid` and `SIGTERM` it. Cleans up the pid file. |
| `dadar logs [-f]` | `tail` on `logs/*.log` for this folder. `-f` follows. |

### Inspection

| Command | Description |
|---|---|
| `dadar status` | Print JSON: node_id, folder, ports, rqlite leader, raft state, peers, applied_index. |
| `dadar shell` | `exec`s the `rqlite` interactive client against this node's HTTP port. Same as `bin/rqlite -H 127.0.0.1 -p <rqlite_http_port>`. |

### Tables

| Command | Description |
|---|---|
| `dadar table list` | Print every user table in the cluster (excludes `sqlite_*` internals). |
| `dadar table new <name>` | Scaffold `src/dadar/tables/<name>.py` with a starter ORM model. Class name is PascalCase'd from `<name>` (so `user_logs` → `UserLogs`). Auto-discovered on next `dadar run`. |
| `dadar table drop <name> [-y]` | `DROP TABLE IF EXISTS <name>` against the local node. Prompts unless `-y`. Replicates cluster-wide. Does **not** delete the model file. |

### Multi-node

| Command | Description |
|---|---|
| `dadar stage <n> [--root DIR] [--base-http N] [--base-rqlite-http N] [--base-rqlite-raft N]` | Create `./stage/node{1..n}/`, pick port triplets (defaults: 8001+, 4001+, 4002+), start node1 as bootstrap, others join. Uses `tmux` if installed (one pane per node); otherwise launches with `subprocess` and writes to `logs/dadar.out`. |

### Development

| Command | Description |
|---|---|
| `dadar test [pytest_args...]` | Run pytest. Extra args are forwarded — `dadar test tests/test_orm_docs.py -v` works. |

### Discovering options

`dadar <command> --help` always works. `dadar table --help` lists the table subcommands.

---

## Testing

### Dadar core

```sh
uv run pytest                                       # full suite (~30s)
uv run pytest tests/test_orm_docs.py                # one file
uv run pytest tests/test_orm_docs.py::test_insert_then_get -v   # one test
uv run dadar test                                   # equivalent to `pytest -x -ra`
```

**No mocks.** The `conftest.py` `rqlite_node` fixture spins up a real
`rqlited` in a temp dir on free ports. This caught the `/readyz` vs
`/status` and the `-join` raft-vs-HTTP-port issues during development.

Test files map to subsystems:

| File | What it covers |
|---|---|
| `tests/test_orm_ddl.py` | `create_table`, `drop_table`, idempotency |
| `tests/test_orm_docs.py` | get / get_all / insert / insert_bulk / update / delete / where building |
| `tests/test_orm_types.py` | Python → SQLite type coercion |
| `tests/test_node_identity.py` | `.node_id` mint, idempotency, read |
| `tests/test_api_core.py` | core `/health`, `/nodes`, user-router mounting |
| `tests/test_app_discover.py` | `DadarApp` + `pyproject` discovery |
| `tests/test_cli_table.py` | `dadar table` subcommands |
| `tests/test_cluster_integration.py` | 2-node raft replication |

### Your downstream app

Copy `examples/widgets/tests/test_items.py` as a template. The pattern: spin
up `rqlited` in a tmp dir, run `bootstrap.ensure_tables(client, your_app.tables)`,
hand `your_app.routers` to `build()`, drive it with `TestClient`. No mocks,
no shared cluster between tests.

Add a test whenever you add a function — `smell.md` says so, and the protocol
surface is too thin to test by hand reliably.

---

## Distribution: how downstream pulls in dadar

### Local editable (today)

For now, dadar isn't published. Downstream apps depend on the local checkout:

```toml
# downstream pyproject.toml
[project]
dependencies = ["dadar"]

[tool.uv.sources]
dadar = { path = "../dadar", editable = true }
```

Then `uv sync` in the downstream project. Edits to dadar's source take effect
on the next `dadar run` — no reinstall.

This is what `examples/widgets/pyproject.toml` does. Works for any layout
where the downstream project lives near a dadar checkout.

### Private git URL (small teams)

When the local-editable assumption breaks (CI, deploys, other engineers
without your filesystem layout), point at a git ref:

```toml
[project]
dependencies = ["dadar @ git+ssh://git@github.com/you/dadar.git@v0.1.0"]
```

Or with `uv`:

```toml
[tool.uv.sources]
dadar = { git = "ssh://git@github.com/you/dadar.git", tag = "v0.1.0" }
```

Pin to a tag (not `main`) so downstream builds are reproducible.

### PyPI (public release)

When you're ready to publish:

1. Pick and reserve the name on [pypi.org](https://pypi.org) (`dadar` may or
   may not be available — check first).
2. Add the missing `[project]` metadata to dadar's `pyproject.toml`: `license`,
   `authors`, `classifiers`, `urls.Homepage`, `urls.Repository`, `readme`.
3. Tag a release: `git tag v0.1.0 && git push --tags`.
4. Build and upload:
   ```sh
   uv build                                       # writes wheels + sdist to ./dist/
   uv publish --token $PYPI_TOKEN dist/*          # or use twine
   ```
5. Downstream now just does `uv add dadar` — no source path, no git URL.

### What about the `rqlited` binary?

`dadar` doesn't bundle `rqlited` — it's a separate ~17MB Go binary with its
own release cadence. Downstream projects can:

- **Reuse dadar's checkout** (editable installs): the `<dadar>/bin/rqlited`
  fallback in `rqlite_proc.binary_path` finds it.
- **Run `scripts/install_rqlite.sh`** from a copy of the script into their
  own `bin/`. The lookup walks up from cwd, so any `bin/rqlited` upward of
  the node folder works.
- **Set `$DADAR_RQLITED=/path/to/rqlited`** explicitly. Highest priority in
  the lookup.
- **Install rqlite system-wide** (e.g. `apt`, `brew`). `$PATH` is the last
  fallback.

When publishing to PyPI, ship a tiny helper command (e.g. `dadar
install-rqlite`) or document the script. Don't try to bundle a Go binary in
a Python wheel — it makes wheels platform-specific and a maintenance burden.

---

## Gotchas

- **Two ports per rqlite**: HTTP (e.g. 4001) for client queries, raft (e.g. 4002) for peer-to-peer. `dadar stage` reserves `4001..4006` for a 3-node setup. `--join` wants the **raft** port.
- **`/readyz`, not `/status`**: rqlite's `/status` returns 200 as soon as the HTTP server is up, *before* a leader exists. Writes during that window 503. The supervisor and tests poll `/readyz` instead.
- **Strong vs weak reads**: the ORM defaults to `level=strong`, which routes the read through the leader. For massive read traffic where staleness is fine, use `client.query(..., level="weak")` against a follower.
- **`stage` cleanup**: `tmux kill-session -t dadar-stage` for the tmux path, otherwise `pkill -f rqlited` (or `dadar stop` from each node folder).
- **Adding a table without restarting all nodes**: `CREATE TABLE IF NOT EXISTS` is idempotent and replicates via raft. Restarting one node is enough to introduce the new table cluster-wide. New nodes joining later get it automatically.

---

## Where to read next

- `examples/widgets/README.md` — the smallest possible complete downstream app.
  Copy its layout for your own project.
- `CLAUDE.md` — high-level architecture and constraints.
- `smell.md` — coding style. Non-negotiable. Files ≤ ~50 lines, functions ≤ 12 lines, file-per-action.
- `src/dadar/app.py` — the `DadarApp` contract you implement.
- `src/dadar/orm/spec.md`, `src/dadar/node/spec.md`, `src/dadar/api/spec.md`, `src/dadar/cli/spec.md`, `src/dadar/tables/spec.md`, `tests/spec.md` — per-directory specs. Each is self-contained enough to rebuild that directory from scratch.
