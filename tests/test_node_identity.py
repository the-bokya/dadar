from dadar.node import identity


def test_mint_writes_node_id_file(tmp_path):
    node_id = identity.read_or_mint(tmp_path)
    assert (tmp_path / ".node_id").read_text().strip() == node_id


def test_mint_is_idempotent(tmp_path):
    first = identity.read_or_mint(tmp_path)
    second = identity.read_or_mint(tmp_path)
    assert first == second


def test_read_missing_returns_none(tmp_path):
    assert identity.read(tmp_path) is None


def test_read_returns_existing(tmp_path):
    (tmp_path / ".node_id").write_text("abc-123\n")
    assert identity.read(tmp_path) == "abc-123"
