from __future__ import annotations

import asyncio
import json
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from sse_starlette.sse import EventSourceResponse

from app.auth.service import get_current_user, get_user_from_token
from app.commerce import service as commerce
from app.database.session import SessionLocal, get_db
from app.models.models import User
from app.schemas.schemas import (
    CancelOrderRequest,
    OrderOut,
    OrderPreviewOut,
    OrderPreviewRequest,
    PlaceOrderRequest,
)

router = APIRouter(prefix="/orders", tags=["Orders"])


def _handle_commerce_error(exc: commerce.CommerceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})


@router.post("/preview", response_model=OrderPreviewOut)
def preview_order_endpoint(
    payload: Optional[OrderPreviewRequest] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderPreviewOut:
    req = payload or OrderPreviewRequest()
    try:
        return commerce.preview_order(
            db,
            user,
            delivery_address=req.delivery_address,
            lat=req.lat,
            lng=req.lng,
        )
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)


@router.post("", response_model=OrderOut)
def place_order_endpoint(
    payload: PlaceOrderRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderOut:
    try:
        return commerce.place_order(
            db,
            user,
            confirmation_id=payload.confirmation_id,
            confirm_high_value=payload.confirm_high_value,
        )
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)


@router.get("", response_model=List[OrderOut])
def list_user_orders(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[OrderOut]:
    return commerce.list_orders(db, user)


@router.get("/{order_id}", response_model=OrderOut)
def get_order_detail(
    order_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderOut:
    try:
        return commerce.get_order(db, user, order_id)
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)


@router.get("/{order_id}/track")
def track_order_endpoint(
    order_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        order = commerce.get_order(db, user, order_id)
        return {
            "order_id": order.id,
            "status": order.status,
            "eta_minutes": order.eta_minutes,
            "last_updated": order.updated_at,
            "status_history": [h.model_dump(mode="json") for h in order.status_history],
            "restaurant_name": order.restaurant_name,
            "delivery_address": order.delivery_address,
            "total_amount": order.total_amount,
        }
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)


@router.post("/{order_id}/cancel")
def cancel_order_endpoint(
    order_id: str,
    payload: Optional[CancelOrderRequest] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    reason = (payload.reason if payload and payload.reason else "Cancelled by customer")
    try:
        res = commerce.cancel_order(db, user, order_id, reason=reason)
        return {
            "cancelled": res["cancelled"],
            "reason": res["reason"],
            "order": res["order"].model_dump(mode="json"),
        }
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)


@router.get("/{order_id}/stream")
async def stream_order_status(
    order_id: str,
    request: Request,
    token: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Live SSE stream for order status transitions (supports Authorization header or ?token= for EventSource)."""
    auth_header = request.headers.get("authorization", "")
    raw_token = auth_header[7:] if auth_header.lower().startswith("bearer ") else token
    if not raw_token:
        raise HTTPException(status_code=401, detail="Authentication required.")
    user = get_user_from_token(db, raw_token)
    try:
        commerce.get_order(db, user, order_id)
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)

    async def event_generator():
        last_key = None
        while True:
            if await request.is_disconnected():
                break
            poll_db = SessionLocal()
            try:
                order = commerce.get_order(poll_db, user, order_id)
                key = (order.status, len(order.status_history))
                if key != last_key:
                    last_key = key
                    yield {
                        "event": "order_status",
                        "data": json.dumps(order.model_dump(mode="json")),
                    }
                if order.status in ("DELIVERED", "CANCELLED"):
                    break
            except commerce.CommerceError:
                break
            finally:
                poll_db.close()
            await asyncio.sleep(2)

    return EventSourceResponse(event_generator())
