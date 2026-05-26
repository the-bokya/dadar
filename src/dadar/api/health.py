from fastapi import APIRouter, Depends

from dadar.api.deps import get_node_id

router = APIRouter()


@router.get("/health")
def health(node_id: str = Depends(get_node_id)) -> dict:
    return {"ok": True, "node_id": node_id}
