import pytest
from fastapi.testclient import TestClient

from dadar.api import build
from dadar.node import bootstrap


@pytest.fixture
def app(client):
    bootstrap.ensure_tables(client)
    yield build(client, node_id="test-node")
    client.execute("DROP TABLE IF EXISTS items")
    client.execute("DROP TABLE IF EXISTS nodes")


@pytest.fixture
def http(app):
    return TestClient(app)


def test_health(http):
    r = http.get("/health")
    assert r.status_code == 200
    assert r.json() == {"ok": True, "node_id": "test-node"}


def test_create_then_list_item(http):
    r = http.post("/items", json={"title": "milk", "qty": 2})
    assert r.status_code == 201
    new_id = r.json()["id"]
    listing = http.get("/items").json()
    assert any(item["id"] == new_id and item["title"] == "milk" for item in listing)


def test_get_404(http):
    assert http.get("/items/99999").status_code == 404


def test_patch_item(http):
    new_id = http.post("/items", json={"title": "milk", "qty": 2}).json()["id"]
    r = http.patch(f"/items/{new_id}", json={"qty": 9})
    assert r.status_code == 200
    assert http.get(f"/items/{new_id}").json()["qty"] == 9


def test_patch_404(http):
    assert http.patch("/items/99999", json={"qty": 1}).status_code == 404


def test_patch_empty_400(http):
    new_id = http.post("/items", json={"title": "milk"}).json()["id"]
    assert http.patch(f"/items/{new_id}", json={}).status_code == 400


def test_delete_item(http):
    new_id = http.post("/items", json={"title": "milk"}).json()["id"]
    assert http.delete(f"/items/{new_id}").status_code == 204
    assert http.get(f"/items/{new_id}").status_code == 404
