from typing import Any

from dadar.orm.types import to_sql


def build(where: dict[str, Any] | None) -> tuple[str, list[Any]]:
    """Equality-only WHERE clause. Returns ('', []) if where is empty/None."""
    if not where:
        return "", []
    parts = [f"{col} = ?" for col in where]
    params = [to_sql(v) for v in where.values()]
    return " WHERE " + " AND ".join(parts), params
