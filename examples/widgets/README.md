# widgets — a reference Dadar downstream app

A tiny FastAPI app that adds an `items` table + `/items` CRUD endpoints on top
of Dadar. Use it as the template for your own project.

## Layout

```
widgets/
├── pyproject.toml              # depends on dadar; declares [tool.dadar].app
├── widgets/
│   ├── tables/
│   │   └── items.py            # ORM subclass
│   ├── routers/
│   │   └── items.py            # FastAPI router
│   └── app.py                  # exports `app = DadarApp(tables=[...], routers=[...])`
├── stage/                      # node folders (gitignored)
└── tests/
    └── test_items.py           # exercises the router end-to-end
```

## Run it

```sh
cd examples/widgets
uv sync
uv run dadar stage 3            # 3-node cluster, items table auto-created
curl -XPOST localhost:8002/items -H 'content-type: application/json' \
  -d '{"title":"milk","qty":2}'
curl localhost:8003/items
```

## What makes this an app

Only one thing: `pyproject.toml` contains

```toml
[tool.dadar]
app = "widgets.app"
tables_dir = "widgets/tables"
```

`dadar run` walks up from the cwd, finds this file, imports `widgets.app`, and
uses the `app` symbol there as the `DadarApp`. Its `tables` are registered
with the cluster on boot; its `routers` are mounted on the FastAPI instance.
