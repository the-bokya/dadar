from typing import Any

from dadar.orm.docs import where as where_mod


def run(orm, where: dict[str, Any]) -> int:
    if not where:
        raise ValueError("delete: refusing to run without `where`. Use drop_table() to wipe.")
    clause, params = where_mod.build(where)
    sql = f"DELETE FROM {orm.name}{clause}"
    result = orm.client.execute(sql, params)
    return result.rows_affected
