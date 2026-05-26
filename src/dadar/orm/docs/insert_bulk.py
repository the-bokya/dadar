from typing import Any

from dadar.orm.types import to_sql


def run(orm, rows: list[dict[str, Any]]) -> list[int | None]:
    if not rows:
        return []
    cols = list(rows[0].keys())
    placeholders = ", ".join(["?"] * len(cols))
    sql = f"INSERT INTO {orm.name} ({', '.join(cols)}) VALUES ({placeholders})"
    stmts = [(sql, [to_sql(r[c]) for c in cols]) for r in rows]
    results = orm.client.execute_many(stmts)
    return [r.last_insert_id for r in results]
