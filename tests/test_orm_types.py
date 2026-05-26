from dadar.orm.types import to_sql


def test_bool_to_int():
    assert to_sql(True) == 1
    assert to_sql(False) == 0


def test_none_passthrough():
    assert to_sql(None) is None


def test_str_passthrough():
    assert to_sql("hello") == "hello"


def test_int_passthrough():
    assert to_sql(42) == 42
