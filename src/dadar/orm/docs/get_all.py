from typing import Any

from dadar.orm.docs import where as where_mod


def run(orm, where: dict[str, Any] | None = None) -> list:
    clause, params = where_mod.build(where)
    rows = orm.client.query(f"SELECT * FROM {orm.name}{clause}", params)
    return [type(orm).from_row(r) for r in rows]
