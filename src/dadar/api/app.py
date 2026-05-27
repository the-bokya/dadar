from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from dadar.api import health, nodes
from dadar.orm import Client


def build(
    client: Client,
    node_id: str,
    user_routers: list[APIRouter] | None = None,
    on_startup: list | None = None,
    on_shutdown: list | None = None,
) -> FastAPI:
    lifespan = _lifespan(client, node_id, on_startup or [], on_shutdown or [])
    app = FastAPI(title="Dadar", version="0.1.0", lifespan=lifespan)
    app.state.client = client
    app.state.node_id = node_id
    app.include_router(health.router)
    app.include_router(nodes.router)
    for router in user_routers or []:
        app.include_router(router)
    return app


def _lifespan(client, node_id, startup_cbs, shutdown_cbs):
    @asynccontextmanager
    async def manage(_app):
        for cb in startup_cbs:
            await _maybe_await(cb(client, node_id))
        yield
        for cb in shutdown_cbs:
            await _maybe_await(cb(client, node_id))
    return manage


async def _maybe_await(result):
    if hasattr(result, "__await__"):
        await result
