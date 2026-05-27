# tables/

Core tables shipped with dadar. Downstream apps put their own tables in
their own package and register them via `DadarApp` (see `dadar/app.py`).

- `nodes.py` — `Nodes` table: cluster registry. Required.
- `__init__.py` — exports `CORE = [Nodes]`. Used by `bootstrap.ensure_tables`
  as the default when no downstream app is configured.

Do not add demo or domain tables here. Put them in a downstream project, or in
`examples/widgets/` if you want to ship a reference app.
