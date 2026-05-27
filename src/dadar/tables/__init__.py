"""Core tables shipped with dadar itself.

`Nodes` is required (the cluster registry). Downstream apps define their own
tables in their own package and register them via a `DadarApp` — see
`dadar.app`.
"""
from dadar.tables.nodes import Nodes

CORE = [Nodes]

__all__ = ["CORE", "Nodes"]
