# orm/

A tiny ORM over rqlite's HTTP API.

## What's here

- `client.py` — `Client`: thin HTTP wrapper around rqlite's `/db/execute` and `/db/query`. Two methods: `execute(sql, params)` for writes, `query(sql, params, level)` for reads. Nothing else.
- `types.py` — Python → SQLite value coercion (bool → 0/1, the rest pass through). Reverse mapping is identity (rqlite returns Python-native via JSON).
- `ddl.py` — `create_table(client, name, fields)` and `drop_table(client, name)`. Pure functions, no class state.
- `base.py` — `ORM` base class. Subclasses set `name` (table name) and `fields` (column → SQLite type DDL string). Exposes `.docs` accessor and `.create_table()` / `.drop_table()`.
- `docs/` — one file per CRUD action. `accessor.py` is the `Docs` class that the ORM exposes; it just delegates to the per-action modules.

## Usage

```python
class Items(ORM):
    name = "items"
    fields = {"id": "INTEGER PRIMARY KEY", "title": "TEXT NOT NULL", "qty": "INTEGER"}

items = Items(client)
items.create_table()
items.docs.insert({"title": "milk", "qty": 2})
row = items.docs.get(where={"title": "milk"})            # → Items instance or None
all_rows = items.docs.get_all(where={"qty": 2})          # → list[Items]
sorted_rows = items.docs.get_all(sort_by="qty", ascending=False)  # → list[Items], ordered
page = items.docs.get_all(limit=20, offset=40)           # → list[Items], rows 41-60
items.docs.update(where={"title": "milk"}, set={"qty": 5})
items.docs.delete(where={"title": "milk"})
items.docs.insert_bulk([{"title": "a"}, {"title": "b"}])
items.drop_table()
```

## Conventions

- `where=` and `set=` are equality-only dicts. Need range / `IN` / `LIKE`? Drop to `client.query(raw_sql, params)`. Don't grow this surface.
- Reads use rqlite's `level=strong` by default for any table where staleness is a correctness bug; callers may pass `level="weak"` for fast follower reads when they know it's safe.
- All values are sent positionally with `?` placeholders.
- `id INTEGER PRIMARY KEY` columns auto-increment. `docs.insert` returns the new row id.

## Why this shape

It's the smallest API that covers the spec. Anything fancier (relations, lazy loading, dirty tracking) belongs out of scope and out of this directory.
