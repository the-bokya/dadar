from typing import Any

from dadar.orm.docs import where as where_mod
from dadar.orm.types import to_sql


def run(orm, where: dict[str, Any], set: dict[str, Any]) -> int:
    if not set:
        raise ValueError("update: `set` must be non-empty")
    set_clause = ", ".join(f"{col} = ?" for col in set)
    set_params = [to_sql(v) for v in set.values()]
    where_clause, where_params = where_mod.build(where)
    sql = f"UPDATE {orm.name} SET {set_clause}{where_clause}"
    result = orm.client.execute(sql, set_params + where_params)
    return result.rows_affected
