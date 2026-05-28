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
    # host is the underlay/private IP this node advertises to peers (raft + the
    # cross-node HTTP proxy + VXLAN endpoints). Defaults to loopback so
    # single-host staging is unchanged. public_host/domain describe external
    # ingress (ssh jump server, Caddy TLS).
    host: str = "127.0.0.1"
    public_host: str | None = None
    domain: str | None = None

    @property
    def rqlite_url(self) -> str:
        # The local FastAPI app always talks to its OWN rqlite over loopback,
        # regardless of what the node advertises to peers.
        return f"http://127.0.0.1:{self.rqlite_http_port}"

    @property
    def is_routable(self) -> bool:
        """True when this node advertises a real address, not loopback."""
        return self.host not in (None, "127.0.0.1", "localhost")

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
    lines = [f"{k} = {_render(v)}" for k, v in data.items() if v is not None]
    (folder / "config.toml").write_text("\n".join(lines) + "\n")


def _render(v) -> str:
    if isinstance(v, str):
        return f'"{v}"'
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)
