from fastapi import APIRouter, Depends

from dadar.api.deps import get_client
from dadar.orm import Client
from dadar.tables import Nodes

router = APIRouter()


@router.get("/nodes")
def list_nodes(client: Client = Depends(get_client)) -> list[dict]:
    nodes = Nodes(client)
    return [n.__dict__ for n in nodes.docs.get_all()]
