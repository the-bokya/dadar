# tests/

Tests run against a real `rqlited` subprocess (per smell.md: no mocks). `conftest.py` provides a session-scoped `rqlite` fixture that boots one in a temp dir on a free port, and a function-scoped `client` fixture that hands back an `orm.Client` with the schema cleared between tests.

## Files

- `conftest.py` — shared fixtures: temp-dir rqlite, ephemeral ports, ORM client, fastapi test client.
- `test_orm_ddl.py` — `create_table` / `drop_table`.
- `test_orm_docs.py` — get / get_all / insert / insert_bulk / update / delete / where.
- `test_orm_types.py` — bool coercion.
- `test_node_identity.py` — `.node_id` mint + idempotency.
- `test_api_items.py` — FastAPI items CRUD against real ORM.
- `test_cluster_integration.py` — spin up 2 rqlite nodes, verify writes replicate.

## Run a single test

```sh
uv run pytest tests/test_orm_docs.py::test_insert_then_get -v
```
