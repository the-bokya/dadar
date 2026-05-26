from typing import Any


def to_sql(value: Any) -> Any:
    """Coerce a Python value to something sqlite (via rqlite JSON) understands."""
    if isinstance(value, bool):
        return 1 if value else 0
    return value


def coerce_row(row: dict) -> dict:
    """Reverse direction. rqlite returns native JSON types — mostly identity for now."""
    return row
