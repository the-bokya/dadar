import socket
import time

import httpx
import pytest

from dadar.config import NodeConfig
from dadar.node import rqlite_proc
from dadar.orm import Client


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_ready(url: str, timeout: float = 20.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if httpx.get(f"{url}/readyz", timeout=1.0).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.1)
    raise TimeoutError(f"rqlite not ready at {url}")


@pytest.fixture
def rqlite_node(tmp_path):
    """Boot one rqlited in a tmp dir. Yields a NodeConfig + Popen."""
    folder = tmp_path / "node"
    folder.mkdir()
    cfg = NodeConfig(
        folder=folder,
        http_port=_free_port(),
        rqlite_http_port=_free_port(),
        rqlite_raft_port=_free_port(),
    )
    proc = rqlite_proc.start(cfg, node_id="test-node")
    try:
        _wait_ready(cfg.rqlite_url)
        yield cfg, proc
    finally:
        rqlite_proc.stop(proc)


@pytest.fixture
def client(rqlite_node):
    cfg, _ = rqlite_node
    c = Client(cfg.rqlite_url)
    yield c
    c.close()
