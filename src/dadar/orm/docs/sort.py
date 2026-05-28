def build(sort_by: str | None, ascending: bool = True) -> str:
    """ORDER BY tail. Returns '' if sort_by is None.

    The column is interpolated, not parameterised — SQL forbids `?` for
    identifiers. Same trust model as where.py's column keys.
    """
    if sort_by is None:
        return ""
    direction = "ASC" if ascending else "DESC"
    return f" ORDER BY {sort_by} {direction}"
