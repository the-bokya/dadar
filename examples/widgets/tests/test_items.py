"""End-to-end test for the widgets app: real rqlite + FastAPI test client."""
import socket
import time

import httpx
import pytest
from fastapi.testclient import TestClient

from dadar.api import build
from dadar.config import NodeConfig
from dadar.node import bootstrap, rqlite_proc
from dadar.orm import Client

from widgets.app import app as widgets_app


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
    raise TimeoutError(url)


@pytest.fixture
def http(tmp_path):
    cfg = NodeConfig(
        folder=tmp_path / "node",
        http_port=_free_port(),
        rqlite_http_port=_free_port(),
        rqlite_raft_port=_free_port(),
    )
    cfg.folder.mkdir()
    proc = rqlite_proc.start(cfg, node_id="widgets-test")
    try:
        _wait_ready(cfg.rqlite_url)
        client = Client(cfg.rqlite_url)
        bootstrap.ensure_tables(client, widgets_app.tables)
        fastapi_app = build(client, "widgets-test", user_routers=widgets_app.routers)
        yield TestClient(fastapi_app)
        client.close()
    finally:
        rqlite_proc.stop(proc)


def test_create_then_list(http):
    new_id = http.post("/items", json={"title": "milk", "qty": 2}).json()["id"]
    listing = http.get("/items").json()
    assert any(i["id"] == new_id and i["title"] == "milk" for i in listing)


def test_patch(http):
    new_id = http.post("/items", json={"title": "milk", "qty": 2}).json()["id"]
    http.patch(f"/items/{new_id}", json={"qty": 9})
    assert http.get(f"/items/{new_id}").json()["qty"] == 9


def test_delete(http):
    new_id = http.post("/items", json={"title": "milk"}).json()["id"]
    http.delete(f"/items/{new_id}")
    assert http.get(f"/items/{new_id}").status_code == 404


def test_health_and_nodes_endpoints_present(http):
    assert http.get("/health").status_code == 200
    assert http.get("/nodes").status_code == 200
