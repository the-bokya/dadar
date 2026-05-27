"""Two-node cluster: write on node1, read on node2.

Uses an inline test-only table so the test isn't coupled to any downstream app.
"""
import socket
import time

import httpx
import pytest

from dadar.config import NodeConfig
from dadar.node import bootstrap, rqlite_proc
from dadar.orm import ORM, Client


class Widgets(ORM):
    name = "widgets"
    fields = {
        "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
        "name": "TEXT NOT NULL",
    }


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_ready(url, timeout=30.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if httpx.get(f"{url}/readyz", timeout=1.0).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.1)
    raise TimeoutError(url)


@pytest.fixture
def cluster(tmp_path):
    n1 = NodeConfig(folder=tmp_path / "n1", http_port=_free_port(),
                    rqlite_http_port=_free_port(), rqlite_raft_port=_free_port())
    n1.folder.mkdir()
    p1 = rqlite_proc.start(n1, node_id="n1")
    procs = [p1]
    try:
        _wait_ready(n1.rqlite_url)
        n2 = NodeConfig(folder=tmp_path / "n2", http_port=_free_port(),
                        rqlite_http_port=_free_port(), rqlite_raft_port=_free_port(),
                        join=f"127.0.0.1:{n1.rqlite_raft_port}")
        n2.folder.mkdir()
        p2 = rqlite_proc.start(n2, node_id="n2")
        procs.append(p2)
        _wait_ready(n2.rqlite_url)
        yield n1, n2
    finally:
        for p in procs:
            rqlite_proc.stop(p)


def test_write_on_one_replicates_to_other(cluster):
    n1, n2 = cluster
    c1 = Client(n1.rqlite_url)
    c2 = Client(n2.rqlite_url)
    bootstrap.ensure_tables(c1, tables=[Widgets])
    Widgets(c1).docs.insert({"name": "milk"})
    row = Widgets(c2).docs.get(where={"name": "milk"})
    assert row is not None
    assert row.name == "milk"
    c1.close()
    c2.close()
