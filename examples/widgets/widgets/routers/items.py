from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from dadar.api.deps import get_client
from dadar.orm import Client

from widgets.tables import Items

router = APIRouter(prefix="/items")


class ItemIn(BaseModel):
    title: str
    qty: int = 0


class ItemPatch(BaseModel):
    title: str | None = None
    qty: int | None = None


@router.get("")
def list_items(client: Client = Depends(get_client)) -> list[dict]:
    return [i.__dict__ for i in Items(client).docs.get_all()]


@router.post("", status_code=201)
def create_item(body: ItemIn, client: Client = Depends(get_client)) -> dict:
    new_id = Items(client).docs.insert(body.model_dump())
    return {"id": new_id, **body.model_dump()}


@router.get("/{item_id}")
def get_item(item_id: int, client: Client = Depends(get_client)) -> dict:
    row = Items(client).docs.get(where={"id": item_id})
    if row is None:
        raise HTTPException(404, "not found")
    return row.__dict__


@router.patch("/{item_id}")
def patch_item(item_id: int, body: ItemPatch, client: Client = Depends(get_client)) -> dict:
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(400, "no fields to update")
    affected = Items(client).docs.update(where={"id": item_id}, set=updates)
    if affected == 0:
        raise HTTPException(404, "not found")
    return {"id": item_id, **updates}


@router.delete("/{item_id}", status_code=204)
def delete_item(item_id: int, client: Client = Depends(get_client)) -> None:
    affected = Items(client).docs.delete(where={"id": item_id})
    if affected == 0:
        raise HTTPException(404, "not found")
