"""Underlay/advertise plumbing: rqlite advertise args + nodes-table columns.

Single-host (host=127.0.0.1) must behave exactly as before; a routable host
must bind 0.0.0.0 and advertise the private IP, and register_self must persist
host/public_host/domain.
"""
from pathlib import Path

from dadar.config import NodeConfig
from dadar.node import bootstrap
from dadar.node.rqlite_proc import _build_args
from dadar.tables import Nodes


def _cfg(tmp: Path, **kw) -> NodeConfig:
    return NodeConfig(folder=tmp, http_port=8000, rqlite_http_port=4001,
                      rqlite_raft_port=4002, **kw)


def test_loopback_host_binds_loopback_no_advertise(tmp_path):
    args = _build_args(_cfg(tmp_path), node_id="n1")
    assert "-http-addr" in args and "127.0.0.1:4001" in args
    assert "-http-adv-addr" not in args
    assert "-raft-adv-addr" not in args


def test_routable_host_binds_wildcard_and_advertises(tmp_path):
    args = _build_args(_cfg(tmp_path, host="10.0.0.5"), node_id="n1")
    assert "0.0.0.0:4001" in args and "0.0.0.0:4002" in args
    assert args[args.index("-http-adv-addr") + 1] == "10.0.0.5:4001"
    assert args[args.index("-raft-adv-addr") + 1] == "10.0.0.5:4002"


def test_register_self_persists_host_columns(client, tmp_path):
    bootstrap.ensure_tables(client)
    cfg = _cfg(tmp_path, host="10.0.0.5", public_host="203.0.113.7", domain="n1.example.com")
    bootstrap.register_self(client, "n1", cfg)
    row = Nodes(client).docs.get(where={"node_id": "n1"}).__dict__
    assert row["host"] == "10.0.0.5"
    assert row["public_host"] == "203.0.113.7"
    assert row["domain"] == "n1.example.com"


def test_register_self_defaults_host_to_loopback(client, tmp_path):
    bootstrap.ensure_tables(client)
    bootstrap.register_self(client, "n2", _cfg(tmp_path))
    row = Nodes(client).docs.get(where={"node_id": "n2"}).__dict__
    assert row["host"] == "127.0.0.1"
    assert row["public_host"] is None
    assert row["domain"] is None
