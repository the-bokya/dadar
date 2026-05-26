# cli/

The `dadar` CLI. One file per subcommand, dispatched from `main.py`.

## Commands

| File | Command | What it does |
|---|---|---|
| `init_cmd.py` | `dadar init` | Initialize the current dir as a node folder. Writes `.node_id` (UUID), `config.toml`, makes `rqlite-data/` and `logs/`. Idempotent. Runs `scripts/install_rqlite.sh` if `bin/rqlited` is missing. |
| `run_cmd.py` | `dadar run [--bootstrap \| --join URL] [--http-port] [--rqlite-http-port] [--rqlite-raft-port]` | Supervise rqlited + uvicorn for this folder. Writes `logs/dadar.pid`. Clean shutdown on Ctrl-C. |
| `status_cmd.py` | `dadar status` | Show `node_id`, leader, peers, raft last_index (from rqlite `/status`). |
| `shell_cmd.py` | `dadar shell` | `exec`s the `rqlite` interactive client against this node. |
| `stop_cmd.py` | `dadar stop` | Reads `logs/dadar.pid` and SIGTERMs it. |
| `logs_cmd.py` | `dadar logs [-f]` | tails `logs/*.log`. |
| `stage_cmd.py` | `dadar stage <n>` | Creates `./stage/node{1..n}/`, picks port triplets, starts node1 bootstrap, others join. Uses `tmux` if installed. |
| `test_cmd.py` | `dadar test` | `pytest -x -ra` |

## Conventions

- The CLI module names use `_cmd.py` suffix because `test.py` would collide with `pytest`'s discovery and `init.py` would collide with Python's package convention. Subcommand names (e.g. `dadar test`) keep the short form.
- A command does argument parsing + delegation. Real work lives in `dadar.node`, `dadar.api`, etc. Don't grow CLI files past ~50 lines.
