import pytest

from dadar.orm import ORM


class Items(ORM):
    name = "items"
    fields = {
        "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
        "title": "TEXT NOT NULL",
        "qty": "INTEGER NOT NULL DEFAULT 0",
    }


@pytest.fixture
def items(client):
    t = Items(client)
    t.create_table()
    yield t
    t.drop_table()


def test_insert_then_get(items):
    new_id = items.docs.insert({"title": "milk", "qty": 2})
    assert new_id is not None
    row = items.docs.get(where={"title": "milk"})
    assert row is not None
    assert row.title == "milk"
    assert row.qty == 2


def test_get_returns_none_for_no_match(items):
    assert items.docs.get(where={"title": "nope"}) is None


def test_get_all_empty(items):
    assert items.docs.get_all() == []


def test_get_all_filtered(items):
    items.docs.insert({"title": "a", "qty": 1})
    items.docs.insert({"title": "b", "qty": 1})
    items.docs.insert({"title": "c", "qty": 2})
    twos = items.docs.get_all(where={"qty": 2})
    assert len(twos) == 1
    assert twos[0].title == "c"


def test_get_all_limit(items):
    items.docs.insert_bulk([{"title": t, "qty": 0} for t in ["a", "b", "c", "d"]])
    page = items.docs.get_all(limit=2)
    assert len(page) == 2


def test_get_all_offset(items):
    items.docs.insert_bulk([{"title": t, "qty": 0} for t in ["a", "b", "c", "d"]])
    rest = items.docs.get_all(offset=2)
    assert [r.title for r in rest] == ["c", "d"]


def test_get_all_limit_and_offset(items):
    items.docs.insert_bulk([{"title": t, "qty": 0} for t in ["a", "b", "c", "d"]])
    page = items.docs.get_all(limit=2, offset=1)
    assert [r.title for r in page] == ["b", "c"]


def test_get_all_limit_with_where(items):
    items.docs.insert_bulk([{"title": t, "qty": 1} for t in ["a", "b", "c"]])
    items.docs.insert({"title": "z", "qty": 9})
    page = items.docs.get_all(where={"qty": 1}, limit=2)
    assert len(page) == 2
    assert all(r.qty == 1 for r in page)


def test_get_all_sort_ascending(items):
    items.docs.insert_bulk([{"title": t, "qty": q} for t, q in [("a", 3), ("b", 1), ("c", 2)]])
    rows = items.docs.get_all(sort_by="qty")
    assert [r.qty for r in rows] == [1, 2, 3]


def test_get_all_sort_descending(items):
    items.docs.insert_bulk([{"title": t, "qty": q} for t, q in [("a", 3), ("b", 1), ("c", 2)]])
    rows = items.docs.get_all(sort_by="qty", ascending=False)
    assert [r.qty for r in rows] == [3, 2, 1]


def test_get_all_sort_with_where(items):
    items.docs.insert_bulk([{"title": t, "qty": 1} for t in ["c", "a", "b"]])
    items.docs.insert({"title": "z", "qty": 9})
    rows = items.docs.get_all(where={"qty": 1}, sort_by="title")
    assert [r.title for r in rows] == ["a", "b", "c"]


def test_get_all_sort_with_limit(items):
    items.docs.insert_bulk([{"title": t, "qty": q} for t, q in [("a", 3), ("b", 1), ("c", 2)]])
    rows = items.docs.get_all(sort_by="qty", ascending=False, limit=2)
    assert [r.qty for r in rows] == [3, 2]


def test_insert_bulk(items):
    ids = items.docs.insert_bulk([
        {"title": "x", "qty": 1},
        {"title": "y", "qty": 2},
        {"title": "z", "qty": 3},
    ])
    assert len(ids) == 3
    assert all(i is not None for i in ids)
    assert len(items.docs.get_all()) == 3


def test_update(items):
    items.docs.insert({"title": "milk", "qty": 2})
    affected = items.docs.update(where={"title": "milk"}, set={"qty": 5})
    assert affected == 1
    assert items.docs.get(where={"title": "milk"}).qty == 5


def test_update_many_rows(items):
    items.docs.insert_bulk([{"title": "a", "qty": 1}, {"title": "b", "qty": 1}])
    affected = items.docs.update(where={"qty": 1}, set={"qty": 9})
    assert affected == 2


def test_update_requires_set(items):
    with pytest.raises(ValueError):
        items.docs.update(where={"title": "milk"}, set={})


def test_delete(items):
    items.docs.insert({"title": "milk", "qty": 2})
    affected = items.docs.delete(where={"title": "milk"})
    assert affected == 1
    assert items.docs.get(where={"title": "milk"}) is None


def test_delete_refuses_empty_where(items):
    items.docs.insert({"title": "milk", "qty": 2})
    with pytest.raises(ValueError):
        items.docs.delete(where={})
