from fastapi import Request

from dadar.orm import Client


def get_client(request: Request) -> Client:
    return request.app.state.client


def get_node_id(request: Request) -> str:
    return request.app.state.node_id
