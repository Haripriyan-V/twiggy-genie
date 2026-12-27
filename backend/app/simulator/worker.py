from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import SessionLocal
from app.models.models import Order, OrderStatusHistory

logger = logging.getLogger(__name__)

ORDER_TRANSITIONS: Dict[str, Optional[str]] = {
    "PLACED": "ACCEPTED",
    "ACCEPTED": "PREPARING",
    "PREPARING": "OUT_FOR_DELIVERY",
    "OUT_FOR_DELIVERY": "DELIVERED",
    "DELIVERED": None,
    "CANCELLED": None,
}

STATE_NOTES: Dict[str, str] = {
    "ACCEPTED": "Restaurant accepted your order.",
    "PREPARING": "Chef is freshly preparing your dishes.",
    "OUT_FOR_DELIVERY": "Delivery partner picked up your order and is on the way.",
    "DELIVERED": "Order delivered! Enjoy your meal.",
}


def advance_order_once(db: Session, order: Order) -> Optional[str]:
    """Advance a single order by one valid state step if applicable."""
    next_state = ORDER_TRANSITIONS.get(order.status)
    if next_state is None:
        return None
    now = datetime.now(timezone.utc)
    order.status = next_state
    order.updated_at = now
    db.add(order)
    db.add(
        OrderStatusHistory(
            order_id=order.id,
            status=next_state,
            note=STATE_NOTES.get(next_state, f"Status updated to {next_state}"),
            timestamp=now,
        )
    )
    return next_state


def step_active_orders(db: Session, *, min_age_seconds: float = 0.0) -> int:
    """Progress active orders whose last update is older than min_age_seconds."""
    now = datetime.now(timezone.utc)
    active = (
        db.query(Order)
        .filter(Order.status.in_(["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY"]))
        .all()
    )
    progressed = 0
    for order in active:
        updated_at = order.updated_at
        if updated_at.tzinfo is None:
            updated_at = updated_at.replace(tzinfo=timezone.utc)
        if (now - updated_at).total_seconds() >= min_age_seconds:
            if advance_order_once(db, order) is not None:
                progressed += 1
    if progressed:
        db.commit()
    return progressed


class OrderSimulator:
    def __init__(self) -> None:
        self._task: Optional[asyncio.Task] = None
        self._stop_event = asyncio.Event()

    async def _run_loop(self) -> None:
        settings = get_settings()
        interval = max(2, int(settings.ORDER_SIMULATOR_INTERVAL_SECONDS))
        logger.info("Order simulator started (interval=%ss)", interval)
        while not self._stop_event.is_set():
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=interval)
            except asyncio.TimeoutError:
                pass
            if self._stop_event.is_set():
                break
            try:
                db = SessionLocal()
                try:
                    step_active_orders(db, min_age_seconds=float(interval))
                finally:
                    db.close()
            except Exception as exc:
                logger.warning("Order simulator tick error: %s", exc)

    def start(self) -> None:
        settings = get_settings()
        if not settings.ORDER_SIMULATOR_ENABLED:
            return
        if self._task is None or self._task.done():
            self._stop_event.clear()
            self._task = asyncio.create_task(self._run_loop())

    async def stop(self) -> None:
        self._stop_event.set()
        if self._task is not None and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None


order_simulator = OrderSimulator()
