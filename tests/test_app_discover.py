import sys
import textwrap

from dadar.app import DadarApp, discover, tables_dir


def test_discover_returns_empty_when_no_pyproject(tmp_path):
    result = discover(tmp_path)
    assert result.tables == []
    assert result.routers == []


def test_discover_returns_empty_when_no_tool_dadar(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "x"\n')
    assert discover(tmp_path).tables == []


def test_discover_imports_referenced_app(tmp_path, monkeypatch):
    pkg = tmp_path / "myapp"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "app.py").write_text(textwrap.dedent("""
        from dadar.app import DadarApp
        from dadar.tables import Nodes
        app = DadarApp(tables=[Nodes])
    """).strip())
    (tmp_path / "pyproject.toml").write_text(
        '[tool.dadar]\napp = "myapp.app"\n'
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    sys.modules.pop("myapp", None); sys.modules.pop("myapp.app", None)
    found = discover(tmp_path)
    assert len(found.tables) == 1
    assert found.tables[0].__name__ == "Nodes"


def test_discover_walks_up(tmp_path):
    deep = tmp_path / "a" / "b" / "c"
    deep.mkdir(parents=True)
    (tmp_path / "pyproject.toml").write_text("[project]\nname = 'x'\n")
    # No [tool.dadar] but we should still find the file (and return empty app)
    assert isinstance(discover(deep), DadarApp)


def test_tables_dir_resolves_relative_to_pyproject(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        '[tool.dadar]\ntables_dir = "src/myapp/tables"\n'
    )
    result = tables_dir(tmp_path / "subdir")
    assert result == (tmp_path / "src" / "myapp" / "tables").resolve()


def test_tables_dir_none_when_absent(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[project]\nname = 'x'\n")
    assert tables_dir(tmp_path) is None
