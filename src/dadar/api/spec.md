# api/

The FastAPI app exposed by each Dadar node.

## What's here

- `app.py` — `build(client, node_id)` factory. Returns a `FastAPI` with all routers mounted. The `client` (an `orm.Client`) and `node_id` are stashed in `app.state` so routers can pull them via `Depends`.
- `deps.py` — small `Depends` helpers (`get_client`, `get_node_id`).
- `health.py` — `GET /health` → `{ok, node_id}`.
- `nodes.py` — `GET /nodes` → list every row in the `nodes` table (cluster view from the local replica).
- `items.py` — `GET /items`, `POST /items`, `GET /items/{id}`, `PATCH /items/{id}`, `DELETE /items/{id}`. Demo endpoints exercising the ORM.

## Conventions

Routers contain HTTP plumbing only — no SQL. They call into ORM models from `dadar.tables`. If a route needs a query the ORM can't express, it adds it to `client.query(...)` inline, never reaches around into `orm.docs.*` to monkeypatch.
