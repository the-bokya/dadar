from typing import Any

from dadar.orm.docs import paginate, where as where_mod


def run(
    orm,
    where: dict[str, Any] | None = None,
    limit: int | None = None,
    offset: int | None = None,
) -> list:
    w_clause, w_params = where_mod.build(where)
    p_clause, p_params = paginate.build(limit, offset)
    sql = f"SELECT * FROM {orm.name}{w_clause}{p_clause}"
    rows = orm.client.query(sql, w_params + p_params)
    return [type(orm).from_row(r) for r in rows]
