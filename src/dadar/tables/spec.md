# tables/

Table model definitions. Each file is one table.

- `nodes.py` — `Nodes` table: cluster membership. Inserted on first boot of each node.
- `items.py` — `Items` table: demo CRUD target, exercises the ORM.
- `__init__.py` — `ALL` registry: list of table classes to auto-create at node boot.

To add a new table:
1. Add `mytable.py` with a class inheriting `ORM` (set `name`, `fields`).
2. Append it to `ALL` in `__init__.py`.
3. `dadar run` will `CREATE TABLE IF NOT EXISTS` it on next boot.
