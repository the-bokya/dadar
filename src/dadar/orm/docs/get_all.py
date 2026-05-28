from typing import Any

from dadar.orm.docs import paginate, sort as sort_mod, where as where_mod


def run(
    orm,
    where: dict[str, Any] | None = None,
    sort_by: str | None = None,
    ascending: bool = True,
    limit: int | None = None,
    offset: int | None = None,
) -> list:
    w_clause, w_params = where_mod.build(where)
    o_clause = sort_mod.build(sort_by, ascending)
    p_clause, p_params = paginate.build(limit, offset)
    sql = f"SELECT * FROM {orm.name}{w_clause}{o_clause}{p_clause}"
    rows = orm.client.query(sql, w_params + p_params)
    return [type(orm).from_row(r) for r in rows]
