"""Core API: /health and /nodes. Domain endpoints live in downstream apps."""
import pytest
from fastapi.testclient import TestClient

from dadar.api import build
from dadar.node import bootstrap


@pytest.fixture
def http(client):
    bootstrap.ensure_tables(client)
    yield TestClient(build(client, node_id="test-node"))
    client.execute("DROP TABLE IF EXISTS nodes")


def test_health(http):
    r = http.get("/health")
    assert r.status_code == 200
    assert r.json() == {"ok": True, "node_id": "test-node"}


def test_nodes_empty_until_registered(http):
    assert http.get("/nodes").json() == []


def test_user_routers_are_mounted(client):
    from fastapi import APIRouter
    bootstrap.ensure_tables(client)
    extra = APIRouter()

    @extra.get("/hello")
    def hello():
        return {"hello": "world"}

    http = TestClient(build(client, "test-node", user_routers=[extra]))
    assert http.get("/hello").json() == {"hello": "world"}
