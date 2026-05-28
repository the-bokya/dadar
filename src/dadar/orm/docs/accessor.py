from typing import Any

from dadar.orm.docs import delete, get, get_all, insert, insert_bulk, update


class Docs:
    """The `.docs` accessor. Delegates to per-action modules."""

    def __init__(self, orm):
        self.orm = orm

    def get(self, where: dict[str, Any]):
        return get.run(self.orm, where)

    def get_all(
        self,
        where: dict[str, Any] | None = None,
        sort_by: str | None = None,
        ascending: bool = True,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list:
        return get_all.run(self.orm, where, sort_by, ascending, limit, offset)

    def insert(self, values: dict[str, Any]) -> int | None:
        return insert.run(self.orm, values)

    def insert_bulk(self, rows: list[dict[str, Any]]) -> list[int | None]:
        return insert_bulk.run(self.orm, rows)

    def update(self, where: dict[str, Any], set: dict[str, Any]) -> int:
        return update.run(self.orm, where, set)

    def delete(self, where: dict[str, Any]) -> int:
        return delete.run(self.orm, where)
