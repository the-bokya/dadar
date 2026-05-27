# api/

The core FastAPI app for a Dadar node. Downstream apps add their own routers
via `DadarApp.routers`.

## What's here

- `app.py` — `build(client, node_id, user_routers=[])` factory. Mounts the
  core routers (health, nodes) and any downstream routers, then returns the
  `FastAPI`. The `client` and `node_id` are stashed in `app.state` so any
  router can pull them via `Depends`.
- `deps.py` — small `Depends` helpers (`get_client`, `get_node_id`).
- `health.py` — `GET /health` → `{ok, node_id}`.
- `nodes.py` — `GET /nodes` → list every row in the `nodes` table.

## Conventions

Routers contain HTTP plumbing only — no SQL. They call into ORM models. If
a route needs a query the ORM can't express, use `client.query(...)` inline.

For domain endpoints (your `/widgets`, `/orders`, etc.), put them in *your*
package's `routers/` directory and add them to your `DadarApp.routers`.
Don't add them here.
