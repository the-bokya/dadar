from typing import Any


def build(limit: int | None, offset: int | None) -> tuple[str, list[Any]]:
    """LIMIT/OFFSET tail. Returns ('', []) if both are None.

    SQLite requires LIMIT before OFFSET; `LIMIT -1` means "no cap".
    """
    if limit is None and offset is None:
        return "", []
    parts: list[str] = ["LIMIT ?"] if limit is not None else ["LIMIT -1"]
    params: list[Any] = [limit] if limit is not None else []
    if offset is not None:
        parts.append("OFFSET ?")
        params.append(offset)
    return " " + " ".join(parts), params
