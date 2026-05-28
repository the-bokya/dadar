# cli/

The `dadar` CLI. One file per subcommand, dispatched from `main.py`.

## Commands

| File | Command | What it does |
|---|---|---|
| `init_cmd.py` | `dadar init [--http-port] [--rqlite-http-port] [--rqlite-raft-port] [--host] [--public-host] [--domain]` | Initialize the current dir as a node folder. Writes `.node_id` (UUID), `config.toml`, makes `rqlite-data/` and `logs/`. Idempotent. Runs `scripts/install_rqlite.sh` if `bin/rqlited` is missing. `--host` is the underlay/private IP this node advertises (default `127.0.0.1`); `--public-host`/`--domain` are the external ingress, persisted for the cluster registry. |
| `run_cmd.py` | `dadar run [--bootstrap \| --join URL] [--http-port] [--rqlite-http-port] [--rqlite-raft-port] [--host] [--public-host] [--domain]` | Supervise rqlited + uvicorn for this folder. Binds uvicorn to `host` (loopback single-host, private IP on bare metal). Writes `logs/dadar.pid`. Clean shutdown on Ctrl-C. CLI flags override `config.toml`. |
| `status_cmd.py` | `dadar status` | Show `node_id`, leader, peers, raft last_index (from rqlite `/status`). |
| `shell_cmd.py` | `dadar shell` | `exec`s the `rqlite` interactive client against this node. |
| `stop_cmd.py` | `dadar stop` | Reads `logs/dadar.pid` and SIGTERMs it. |
| `logs_cmd.py` | `dadar logs [-f]` | tails `logs/*.log`. |
| `stage_cmd.py` | `dadar stage <n>` | Creates `./stage/node{1..n}/`, picks port triplets, starts node1 bootstrap, others join. Uses `tmux` if installed. |
| `test_cmd.py` | `dadar test` | `pytest -x -ra` |
| `table/list_cmd.py` | `dadar table list` | Print all tables in the local rqlite (skips `sqlite_*` internal ones). |
| `table/new_cmd.py` | `dadar table new <name>` | Scaffold a starter ORM model at `<[tool.dadar].tables_dir>/<name>.py`, resolved from the nearest `pyproject.toml`. Errors if the file already exists. Falls back to dadar's own `src/dadar/tables/` only when run inside dadar's checkout (no downstream pyproject). Reminds the caller to add the class to `DadarApp.tables`. |
| `table/drop_cmd.py` | `dadar table drop <name> [-y]` | `DROP TABLE IF EXISTS <name>` against the local node. Prompts for confirmation unless `-y`. Replicates cluster-wide via raft. |

## Conventions

- The CLI module names use `_cmd.py` suffix because `test.py` would collide with `pytest`'s discovery and `init.py` would collide with Python's package convention. Subcommand names (e.g. `dadar test`) keep the short form.
- A command does argument parsing + delegation. Real work lives in `dadar.node`, `dadar.api`, etc. Don't grow CLI files past ~50 lines.
