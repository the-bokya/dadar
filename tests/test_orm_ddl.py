from dadar.orm import ORM


class Things(ORM):
    name = "things"
    fields = {"id": "INTEGER PRIMARY KEY", "name": "TEXT"}


def test_create_and_drop_table(client):
    things = Things(client)
    things.create_table()
    assert client.query("SELECT name FROM sqlite_master WHERE type='table' AND name='things'")
    things.drop_table()
    assert client.query("SELECT name FROM sqlite_master WHERE type='table' AND name='things'") == []


def test_create_table_is_idempotent(client):
    things = Things(client)
    things.create_table()
    things.create_table()  # would raise without IF NOT EXISTS
    things.drop_table()


def test_orm_requires_name_and_fields():
    import pytest

    class Bad(ORM):
        pass

    with pytest.raises(ValueError):
        Bad(client=None)
