from dadar.orm import ddl
from dadar.orm.client import Client
from dadar.orm.docs.accessor import Docs


class ORM:
    """Base class for a table. Subclass and set `name` + `fields`."""

    name: str = ""
    fields: dict[str, str] = {}

    def __init__(self, client: Client):
        if not self.name or not self.fields:
            raise ValueError(f"{type(self).__name__} must set `name` and `fields`")
        self.client = client
        self.docs = Docs(self)

    def create_table(self) -> None:
        ddl.create_table(self.client, self.name, self.fields)

    def drop_table(self) -> None:
        ddl.drop_table(self.client, self.name)

    @classmethod
    def from_row(cls, row: dict) -> "ORM":
        """Build an instance from a returned row. Subclasses can override for typed attrs."""
        inst = cls.__new__(cls)
        inst.__dict__.update(row)
        return inst

    def __repr__(self) -> str:
        attrs = {k: v for k, v in self.__dict__.items() if k in self.fields}
        return f"{type(self).__name__}({attrs})"
