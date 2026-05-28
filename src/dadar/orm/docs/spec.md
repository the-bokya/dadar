# orm/docs/

Per-action CRUD modules for the ORM. One file per action; `accessor.py`
glues them onto an `ORM` instance as `.docs`.

This directory is the entire surface area for row-level reads and writes.
DDL (`create_table`, `drop_table`) lives one level up in `orm/ddl.py`.

## Layout

```
docs/
├── __init__.py     # re-exports `Docs`
├── accessor.py     # `Docs` class — the `.docs` attribute on an ORM
├── where.py        # build('') a parameterised equality WHERE clause
├── sort.py         # build ORDER BY tail for `get_all`
├── paginate.py     # build LIMIT/OFFSET tail for `get_all`
├── get.py          # SELECT ... LIMIT 1 → one instance or None
├── get_all.py      # SELECT ... [ORDER BY ...] [LIMIT ? OFFSET ?] → list[instance]
├── insert.py       # INSERT one row → last_insert_id
├── insert_bulk.py  # INSERT many rows in one batch → list[last_insert_id]
├── update.py       # UPDATE ... SET ... WHERE ... → rows_affected
└── delete.py       # DELETE ... WHERE ... → rows_affected
```

Every action module exports exactly one function, `run(orm, ...)`. The
first argument is always the `ORM` instance — actions read `orm.name`
(table name), `orm.client` (the rqlite HTTP client), and call
`type(orm).from_row(...)` to hydrate result rows back into instances.

## The `Docs` accessor (`accessor.py`)

A trivial dispatcher. Each ORM instance instantiates one `Docs(self)` and
binds it to `self.docs`. Every method just calls the matching module's
`run()`:

| Method | Module | Signature |
|---|---|---|
| `get(where)` | `get.py` | `dict → ORM \| None` |
| `get_all(where=None, sort_by=None, ascending=True, limit=None, offset=None)` | `get_all.py` | `(dict\|None, str\|None, bool, int\|None, int\|None) → list[ORM]` |
| `insert(values)` | `insert.py` | `dict → int \| None` |
| `insert_bulk(rows)` | `insert_bulk.py` | `list[dict] → list[int \| None]` |
| `update(where, set)` | `update.py` | `(dict, dict) → int` |
| `delete(where)` | `delete.py` | `dict → int` |

No business logic in the accessor — if you find yourself wanting to add
some, push it into the per-action module instead.

## The `where` helper (`where.py`)

```python
def build(where: dict[str, Any] | None) -> tuple[str, list[Any]]:
    """Equality-only WHERE clause. Returns ('', []) if where is empty/None."""
```

Joins each `col` in `where` with `AND` as `col = ?`. Values are run
through `orm.types.to_sql` (bool → 0/1, everything else identity) and
returned positionally. An empty or `None` input yields `('', [])` so the
caller can blindly concatenate.

This is the only place WHERE-clause building happens. `get`, `get_all`,
`update`, and `delete` all call it.

## The `sort` helper (`sort.py`)

```python
def build(sort_by: str | None, ascending: bool = True) -> str:
    """ORDER BY tail. Returns '' if sort_by is None."""
```

Only `get_all` uses this. Emits ` ORDER BY {col} ASC|DESC`, or `''` when
`sort_by` is `None` so the caller can blindly concatenate. Unlike
`where`/`paginate` it returns a bare string (no params): SQL forbids `?`
for identifiers, so the column name is interpolated directly — same trust
model as `where.py`'s column keys. No validation of the column name or
the row count; a bad column surfaces as an rqlite error.

## The `paginate` helper (`paginate.py`)

```python
def build(limit: int | None, offset: int | None) -> tuple[str, list[Any]]:
    """LIMIT/OFFSET tail. Returns ('', []) if both are None."""
```

Only `get_all` uses this today, but it lives in its own file for the same
reason `where.py` does: keeps `get_all.run()` under the twelve-line
budget and isolates the SQLite-ism that `OFFSET` requires a preceding
`LIMIT` (we emit `LIMIT -1` — meaning "no cap" — when only `offset` is
given). No validation: negative or absurd values are the caller's
problem and will surface as rqlite errors.

## Actions

Each action stays well under twelve lines. The recipe is the same:

1. Build SQL from `orm.name`, the input dict's keys, and `?` placeholders.
2. Coerce values via `to_sql`.
3. Call `orm.client.execute(...)` for writes or `orm.client.query(...)`
   for reads.
4. Map the result back: `last_insert_id` / `rows_affected` /
   `type(orm).from_row(row)`.

### `get.run(orm, where)`

`SELECT * FROM {orm.name}{WHERE} LIMIT 1`. Returns
`type(orm).from_row(rows[0])` if any row came back, else `None`.

### `get_all.run(orm, where=None, sort_by=None, ascending=True, limit=None, offset=None)`

`SELECT * FROM {orm.name}{WHERE}{ORDER BY}{LIMIT/OFFSET}` — clause order
matters; SQL wants `ORDER BY` before `LIMIT`. Returns
`[type(orm).from_row(r) for r in rows]`. With no `where`, returns the
whole table — pass `limit` (and optionally `offset`) for paging when the
table is large. `offset` without `limit` is allowed and emits
`LIMIT -1 OFFSET ?` so SQLite returns everything past the offset. Pass
`sort_by="col"` for a deterministic order (`ascending=False` for
descending); without it, row order is whatever rqlite returns.

### `insert.run(orm, values)`

`INSERT INTO {orm.name} (cols...) VALUES (?, ?, ...)`. Returns
`result.last_insert_id`. For tables without an autoincrement primary key
this may be `None` — that's fine.

### `insert_bulk.run(orm, rows)`

Same SQL as `insert`, batched. Uses `client.execute_many(stmts)` so all
rows go in one round-trip to rqlite. Empty input short-circuits to `[]`.
Assumes every row has the same keys as `rows[0]` — callers are
responsible for that.

### `update.run(orm, where, set)`

`UPDATE {orm.name} SET col = ?, ... {WHERE}`. Raises `ValueError` if
`set` is empty (silent no-op updates are a footgun). Returns
`result.rows_affected`.

### `delete.run(orm, where)`

`DELETE FROM {orm.name} {WHERE}`. Raises `ValueError` if `where` is
empty — to wipe a table, call `orm.drop_table()` explicitly. Returns
`result.rows_affected`.

## Conventions

- **Equality only.** `where` and `set` are flat `{col: value}` dicts.
  Need `IN`, `LIKE`, ranges, `OR`? Drop to `client.execute(raw_sql,
  params)` or `client.query(...)`. Do not grow this surface.
- **Positional `?` placeholders only.** Named params are rqlite-supported
  but we don't use them — keeps the SQL and the params list trivially
  auditable.
- **All values go through `to_sql`.** Never push raw Python into the
  params list; let `types.py` decide the coercion.
- **Hydrate via `type(orm).from_row(...)`.** Don't return raw dicts from
  reads — the caller asked for `Items`, give them `Items`.
- **One `run()` per file.** If an action needs helpers, they live in the
  same file (private) unless they're reused; reusable helpers graduate
  to their own file (that's how `where.py` was born).
- **No mocking in tests.** Spin up a real `rqlited` against a temp dir.
  The SQL we emit is the contract; mocked clients hide bugs.

## Rebuilding from scratch

If this directory vanishes, you can rebuild it by:

1. Create `where.py`, `sort.py`, and `paginate.py` first — `get_all`
   needs all three, the rest need `where`.
2. Then `insert.py` and `insert_bulk.py` (no clause deps, just
   `to_sql`).
3. Then `get.py`, `get_all.py`, `update.py`, `delete.py` — all
   `where`-clients; `get_all` additionally uses `sort` and `paginate`.
4. Then `accessor.py` — pure delegation, one method per module.
5. `__init__.py` re-exports `Docs`.
6. Tests live in `tests/test_orm_docs.py` and run against a real
   `rqlited`. Every action gets at least one happy-path test plus the
   guard cases (`update` with empty `set`, `delete` with empty `where`,
   `get_all` with `limit`/`offset`/`sort_by`).
