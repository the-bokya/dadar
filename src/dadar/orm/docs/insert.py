from typing import Any

from dadar.orm.types import to_sql


def run(orm, values: dict[str, Any]) -> int | None:
    cols = list(values.keys())
    placeholders = ", ".join(["?"] * len(cols))
    sql = f"INSERT INTO {orm.name} ({', '.join(cols)}) VALUES ({placeholders})"
    result = orm.client.execute(sql, [to_sql(values[c]) for c in cols])
    return result.last_insert_id
