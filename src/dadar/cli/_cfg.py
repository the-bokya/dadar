from pathlib import Path

import click

from dadar.config import NodeConfig, load


def load_cfg(folder: Path, overrides: dict | None = None) -> NodeConfig:
    """Merge config.toml with CLI overrides. CLI wins when non-None / non-False."""
    data = load(folder)
    for k, v in (overrides or {}).items():
        if v is not None and v is not False:
            data[k] = v
    _require(data, ["http_port", "rqlite_http_port", "rqlite_raft_port"])
    return NodeConfig(
        folder=folder,
        http_port=data["http_port"],
        rqlite_http_port=data["rqlite_http_port"],
        rqlite_raft_port=data["rqlite_raft_port"],
        join=data.get("join"),
        bootstrap=data.get("bootstrap", False),
        host=data.get("host", "127.0.0.1"),
        public_host=data.get("public_host"),
        domain=data.get("domain"),
    )


def _require(d: dict, keys: list[str]) -> None:
    missing = [k for k in keys if k not in d]
    if missing:
        raise click.ClickException(
            f"missing config: {missing}. Run `dadar init` first or pass via CLI."
        )
