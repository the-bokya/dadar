import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class NodeConfig:
    folder: Path
    http_port: int
    rqlite_http_port: int
    rqlite_raft_port: int
    join: str | None = None
    bootstrap: bool = False

    @property
    def rqlite_url(self) -> str:
        return f"http://127.0.0.1:{self.rqlite_http_port}"

    @property
    def node_id_file(self) -> Path:
        return self.folder / ".node_id"

    @property
    def data_dir(self) -> Path:
        return self.folder / "rqlite-data"

    @property
    def logs_dir(self) -> Path:
        return self.folder / "logs"


def load(folder: Path) -> dict:
    path = folder / "config.toml"
    if not path.exists():
        return {}
    return tomllib.loads(path.read_text())


def save(folder: Path, data: dict) -> None:
    lines = [f"{k} = {_render(v)}" for k, v in data.items()]
    (folder / "config.toml").write_text("\n".join(lines) + "\n")


def _render(v) -> str:
    if isinstance(v, str):
        return f'"{v}"'
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)
