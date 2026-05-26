from fastapi import FastAPI

from dadar.api import health, items, nodes
from dadar.orm import Client


def build(client: Client, node_id: str) -> FastAPI:
    app = FastAPI(title="Dadar", version="0.1.0")
    app.state.client = client
    app.state.node_id = node_id
    app.include_router(health.router)
    app.include_router(nodes.router)
    app.include_router(items.router)
    return app
