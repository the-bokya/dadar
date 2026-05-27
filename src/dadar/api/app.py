from fastapi import APIRouter, FastAPI

from dadar.api import health, nodes
from dadar.orm import Client


def build(client: Client, node_id: str, user_routers: list[APIRouter] | None = None) -> FastAPI:
    app = FastAPI(title="Dadar", version="0.1.0")
    app.state.client = client
    app.state.node_id = node_id
    app.include_router(health.router)
    app.include_router(nodes.router)
    for router in user_routers or []:
        app.include_router(router)
    return app
