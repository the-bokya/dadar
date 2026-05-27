import pytest
from click.testing import CliRunner

import dadar.tables as tables_pkg
from dadar.cli.table import drop_cmd, list_cmd, new_cmd
from dadar.config import save
from dadar.node import bootstrap
from dadar.orm import ORM


class Items(ORM):
    name = "items"
    fields = {
        "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
        "title": "TEXT NOT NULL",
        "qty": "INTEGER NOT NULL DEFAULT 0",
    }


def test_new_scaffolds_file(monkeypatch, tmp_path):
    monkeypatch.setattr(tables_pkg, "__path__", [str(tmp_path)])
    result = CliRunner().invoke(new_cmd.cmd, ["widgets"])
    assert result.exit_code == 0, result.output
    file = tmp_path / "widgets.py"
    assert file.exists()
    body = file.read_text()
    assert "class Widgets(ORM):" in body
    assert 'name = "widgets"' in body


def test_new_pascalcases_compound_name(monkeypatch, tmp_path):
    monkeypatch.setattr(tables_pkg, "__path__", [str(tmp_path)])
    CliRunner().invoke(new_cmd.cmd, ["user_logs"])
    assert "class UserLogs(ORM):" in (tmp_path / "user_logs.py").read_text()


def test_new_refuses_invalid_name(monkeypatch, tmp_path):
    monkeypatch.setattr(tables_pkg, "__path__", [str(tmp_path)])
    result = CliRunner().invoke(new_cmd.cmd, ["1bad"])
    assert result.exit_code != 0
    assert "not a valid table name" in result.output


def test_new_refuses_overwrite(monkeypatch, tmp_path):
    monkeypatch.setattr(tables_pkg, "__path__", [str(tmp_path)])
    (tmp_path / "widgets.py").write_text("# exists\n")
    result = CliRunner().invoke(new_cmd.cmd, ["widgets"])
    assert result.exit_code != 0
    assert "already exists" in result.output


@pytest.fixture
def node_folder(rqlite_node, monkeypatch):
    cfg, _ = rqlite_node
    save(cfg.folder, {
        "http_port": cfg.http_port,
        "rqlite_http_port": cfg.rqlite_http_port,
        "rqlite_raft_port": cfg.rqlite_raft_port,
    })
    monkeypatch.chdir(cfg.folder)
    return cfg


def test_list_shows_bootstrapped_tables(node_folder, client):
    bootstrap.ensure_tables(client, tables=[Items])
    result = CliRunner().invoke(list_cmd.cmd)
    assert result.exit_code == 0, result.output
    names = result.output.split()
    assert "items" in names
    assert "nodes" in names


def test_drop_removes_table(node_folder, client):
    bootstrap.ensure_tables(client, tables=[Items])
    Items(client).docs.insert({"title": "x", "qty": 1})
    result = CliRunner().invoke(drop_cmd.cmd, ["items", "-y"])
    assert result.exit_code == 0, result.output
    remaining = client.query(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='items'"
    )
    assert remaining == []


def test_drop_requires_confirmation_without_yes(node_folder, client):
    bootstrap.ensure_tables(client, tables=[Items])
    result = CliRunner().invoke(drop_cmd.cmd, ["items"], input="n\n")
    assert result.exit_code != 0  # click aborts
    still_there = client.query(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='items'"
    )
    assert still_there
