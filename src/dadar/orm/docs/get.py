from typing import Any

from dadar.orm.docs import where as where_mod


def run(orm, where: dict[str, Any]):
    clause, params = where_mod.build(where)
    rows = orm.client.query(f"SELECT * FROM {orm.name}{clause} LIMIT 1", params)
    return type(orm).from_row(rows[0]) if rows else None
