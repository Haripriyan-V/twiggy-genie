from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.service import get_current_user
from app.commerce import service as commerce
from app.database.session import get_db
from app.models.models import User
from app.schemas.schemas import (
    CartOut,
    GroupOrderAddItemRequest,
    GroupOrderCreateRequest,
)

router = APIRouter(prefix="/group-orders", tags=["Group Orders"])


def _handle_commerce_error(exc: commerce.CommerceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})


@router.post("")
def create_group(
    payload: GroupOrderCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        return commerce.create_group_order(db, user, payload.title, payload.restaurant_id)
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)


@router.get("/{share_code}")
def get_group(share_code: str, db: Session = Depends(get_db)) -> dict:
    try:
        return commerce.get_group_order(db, share_code)
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)


@router.post("/{share_code}/items")
def add_group_item(
    share_code: str,
    payload: GroupOrderAddItemRequest,
    db: Session = Depends(get_db),
) -> dict:
    try:
        return commerce.add_group_order_item(
            db,
            share_code,
            participant_name=payload.participant_name,
            dish_id=payload.dish_id,
            quantity=payload.quantity,
        )
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)


@router.post("/{share_code}/checkout-to-cart", response_model=CartOut)
def import_to_cart(
    share_code: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartOut:
    try:
        return commerce.import_group_order_to_cart(db, user, share_code)
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)
