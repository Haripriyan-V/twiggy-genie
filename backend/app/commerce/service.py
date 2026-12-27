from __future__ import annotations

import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import update
from sqlalchemy.orm import Session, joinedload

from app.commerce.geo import (
    calculate_delivery_eta,
    geocode_address,
    haversine_km,
)
from app.commerce.guardrails import (
    check_restaurant_operating_status,
    is_dish_allergen_safe,
    is_dish_diet_compatible,
    normalize_allergen_list,
    validate_dish_for_user,
)
from app.core.config import get_settings
from app.core.security import generate_confirmation_id, hash_payload
from app.models.models import (
    Cart,
    CartItem,
    Dish,
    GroupOrderItem,
    GroupOrderSession,
    Order,
    OrderConfirmation,
    OrderItem,
    OrderStatusHistory,
    Restaurant,
    User,
    UserPreference,
)
from app.schemas.schemas import (
    CartItemOut,
    CartOut,
    DishOut,
    OrderItemOut,
    OrderOut,
    OrderPreviewOut,
    OrderStatusHistoryOut,
    RestaurantMenuOut,
    RestaurantOut,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_aware(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class CommerceError(Exception):
    def __init__(self, message: str, *, code: str = "COMMERCE_ERROR", status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


def _effective_allergens(user: Optional[User], extra_exclude: Optional[List[str]] = None) -> List[str]:
    base = list(user.allergens or []) if user else []
    extra = list(extra_exclude or [])
    return normalize_allergen_list(base + extra)


def _dish_matches_filters(
    dish: Dish,
    *,
    diet: Optional[str] = None,
    allergens: Optional[List[str]] = None,
    vegetarian: Optional[bool] = None,
    jain_friendly: Optional[bool] = None,
    max_price: Optional[float] = None,
    min_spice: Optional[int] = None,
    max_spice: Optional[int] = None,
    spice_level: Optional[int] = None,
    max_prep_minutes: Optional[int] = None,
    query: Optional[str] = None,
) -> bool:
    if not dish.is_available:
        return False
    if diet:
        ok_diet, _ = is_dish_diet_compatible(dish, diet)
        if not ok_diet:
            return False
    if allergens:
        ok_all, _ = is_dish_allergen_safe(dish, allergens)
        if not ok_all:
            return False
    if vegetarian is True and dish.veg_type != "veg":
        return False
    if jain_friendly is True and (not dish.jain_friendly or dish.veg_type != "veg"):
        return False
    if max_price is not None and dish.price > max_price:
        return False
    if spice_level is not None and dish.spice_level < spice_level:
        return False
    if min_spice is not None and dish.spice_level < min_spice:
        return False
    if max_spice is not None and dish.spice_level > max_spice:
        return False
    if max_prep_minutes is not None and dish.prep_minutes > max_prep_minutes:
        return False
    if query:
        q = query.strip().lower()
        if q not in dish.name.lower() and q != dish.id.lower():
            return False
    return True


def _dish_to_out(dish: Dish) -> DishOut:
    return DishOut(
        id=dish.id,
        restaurant_id=dish.restaurant_id,
        name=dish.name,
        veg_type=dish.veg_type,
        jain_friendly=dish.jain_friendly,
        spice_level=dish.spice_level,
        allergens=list(dish.allergens or []),
        price=dish.price,
        prep_minutes=dish.prep_minutes,
        rating=dish.rating,
        is_available=dish.is_available,
    )


def search_restaurants(
    db: Session,
    *,
    user: Optional[User] = None,
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    vegetarian: Optional[bool] = None,
    jain_friendly: Optional[bool] = None,
    min_rating: Optional[float] = None,
    max_budget: Optional[float] = None,
    max_eta: Optional[int] = None,
    spice_level: Optional[int] = None,
    max_spice: Optional[int] = None,
    exclude_allergens: Optional[List[str]] = None,
    open_only: bool = True,
    price_band: Optional[int] = None,
    query: Optional[str] = None,
    sort_by: str = "rating",
    page: int = 1,
    page_size: int = 20,
    include_dishes: bool = True,
) -> Dict[str, Any]:
    effective_city = city or (user.city if user else None)
    effective_diet = user.diet if user else ("jain" if jain_friendly else ("veg" if vegetarian else None))
    if vegetarian and effective_diet in (None, "nonveg", "eggetarian"):
        effective_diet = "veg"
    if jain_friendly:
        effective_diet = "jain"
    effective_allergens = _effective_allergens(user, exclude_allergens)

    q = db.query(Restaurant).options(joinedload(Restaurant.dishes))
    if effective_city:
        q = q.filter(Restaurant.city.ilike(effective_city.strip()))
    if cuisine:
        q = q.filter(Restaurant.cuisine.ilike(f"%{cuisine.strip()}%"))
    if min_rating is not None:
        q = q.filter(Restaurant.rating >= min_rating)
    if price_band is not None:
        q = q.filter(Restaurant.price_band == price_band)

    restaurants = q.all()

    user_lat = user.lat if user else None
    user_lng = user.lng if user else None

    results: List[RestaurantOut] = []
    q_lower = query.strip().lower() if query else None

    for r in restaurants:
        is_accepting, _ = check_restaurant_operating_status(r)
        if open_only and not is_accepting:
            continue

        rest_match = False
        if q_lower:
            rest_match = (
                q_lower in r.name.lower()
                or q_lower == r.id.lower()
                or q_lower in r.cuisine.lower()
            )

        # Estimate travel time for this restaurant if user coordinates exist
        dist_km: Optional[float] = None
        travel_overhead_eta: Optional[int] = None
        if user_lat is not None and user_lng is not None:
            eta_info = calculate_delivery_eta(r.lat, r.lng, user_lat, user_lng, [(0, 1)])
            dist_km = eta_info.distance_km
            travel_overhead_eta = eta_info.eta_minutes  # travel + overhead without prep

        max_prep_allowed: Optional[int] = None
        if max_eta is not None and travel_overhead_eta is not None:
            max_prep_allowed = max_eta - travel_overhead_eta
            if max_prep_allowed < 0:
                continue

        # Filter dishes strictly for user diet, allergens, budget, spice, ETA, and query
        matched_dishes: List[Dish] = []
        for d in r.dishes:
            dish_query = None if rest_match else q_lower
            if _dish_matches_filters(
                d,
                diet=effective_diet,
                allergens=effective_allergens,
                vegetarian=vegetarian,
                jain_friendly=jain_friendly,
                max_price=max_budget,
                spice_level=spice_level,
                max_spice=max_spice,
                max_prep_minutes=max_prep_allowed,
                query=dish_query,
            ):
                matched_dishes.append(d)

        if q_lower and not rest_match and not matched_dishes:
            continue
        if (
            vegetarian
            or jain_friendly
            or max_budget is not None
            or spice_level is not None
            or max_spice is not None
            or max_eta is not None
            or effective_allergens
            or effective_diet in ("veg", "jain", "eggetarian")
        ) and not matched_dishes:
            continue

        matched_dishes.sort(key=lambda x: (-x.rating, x.price))

        rep_eta: Optional[int] = None
        if user_lat is not None and user_lng is not None:
            sample_prep = matched_dishes[0].prep_minutes if matched_dishes else 15
            rep_eta = calculate_delivery_eta(r.lat, r.lng, user_lat, user_lng, [(sample_prep, 1)]).eta_minutes

        if max_eta is not None and rep_eta is not None and rep_eta > max_eta:
            continue

        results.append(
            RestaurantOut(
                id=r.id,
                name=r.name,
                city=r.city,
                cuisine=r.cuisine,
                description=r.description,
                lat=r.lat,
                lng=r.lng,
                rating=r.rating,
                open_hours=r.open_hours,
                is_open=r.is_open,
                price_band=r.price_band,
                eta_minutes=rep_eta,
                distance_km=dist_km,
                matching_dishes=[_dish_to_out(d) for d in matched_dishes[:8]] if include_dishes else None,
            )
        )

    if sort_by == "eta":
        results.sort(key=lambda x: (x.eta_minutes if x.eta_minutes is not None else 9999, -x.rating))
    elif sort_by == "price_band":
        results.sort(key=lambda x: (x.price_band, -x.rating))
    else:
        results.sort(key=lambda x: (-x.rating, x.eta_minutes if x.eta_minutes is not None else 9999))

    total = len(results)
    start = max(0, (page - 1) * page_size)
    end = start + page_size
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "restaurants": results[start:end],
    }


def get_restaurant_by_id(db: Session, restaurant_id: str, user: Optional[User] = None) -> RestaurantOut:
    rid = restaurant_id.strip().upper()
    r = db.get(Restaurant, rid)
    if r is None:
        raise CommerceError(f"Restaurant '{restaurant_id}' not found.", code="NOT_FOUND", status_code=404)
    eta_mins = None
    dist_km = None
    if user and user.lat is not None and user.lng is not None:
        eta = calculate_delivery_eta(r.lat, r.lng, user.lat, user.lng, [(15, 1)])
        eta_mins = eta.eta_minutes
        dist_km = eta.distance_km
    return RestaurantOut(
        id=r.id,
        name=r.name,
        city=r.city,
        cuisine=r.cuisine,
        description=r.description,
        lat=r.lat,
        lng=r.lng,
        rating=r.rating,
        open_hours=r.open_hours,
        is_open=r.is_open,
        price_band=r.price_band,
        eta_minutes=eta_mins,
        distance_km=dist_km,
    )


def get_menu(
    db: Session,
    *,
    restaurant_id: str,
    user: Optional[User] = None,
    vegetarian: Optional[bool] = None,
    jain_friendly: Optional[bool] = None,
    max_price: Optional[float] = None,
    spice_level: Optional[int] = None,
    exclude_allergens: Optional[List[str]] = None,
    enforce_user_safety: bool = True,
) -> RestaurantMenuOut:
    rid = restaurant_id.strip().upper()
    r = db.get(Restaurant, rid)
    if r is None:
        raise CommerceError(f"Restaurant '{restaurant_id}' not found.", code="NOT_FOUND", status_code=404)

    dishes = db.query(Dish).filter(Dish.restaurant_id == rid).order_by(Dish.id).all()
    effective_diet = None
    effective_allergens: List[str] = normalize_allergen_list(exclude_allergens or [])
    if enforce_user_safety and user is not None:
        effective_diet = user.diet
        effective_allergens = _effective_allergens(user, exclude_allergens)

    if jain_friendly:
        effective_diet = "jain"
    elif vegetarian and effective_diet in (None, "nonveg", "eggetarian"):
        effective_diet = "veg"

    filtered = [
        _dish_to_out(d)
        for d in dishes
        if _dish_matches_filters(
            d,
            diet=effective_diet,
            allergens=effective_allergens,
            vegetarian=vegetarian,
            jain_friendly=jain_friendly,
            max_price=max_price,
            spice_level=spice_level,
        )
    ]

    rest_out = get_restaurant_by_id(db, rid, user=user)
    return RestaurantMenuOut(restaurant=rest_out, dishes=filtered, total_dishes=len(filtered))


def search_dishes(
    db: Session,
    *,
    user: Optional[User] = None,
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    vegetarian: Optional[bool] = None,
    jain_friendly: Optional[bool] = None,
    spice_level: Optional[int] = None,
    max_spice: Optional[int] = None,
    exclude_allergens: Optional[List[str]] = None,
    max_price: Optional[float] = None,
    max_prep_minutes: Optional[int] = None,
    query: Optional[str] = None,
    open_only: bool = True,
    page: int = 1,
    page_size: int = 25,
) -> Dict[str, Any]:
    effective_city = city or (user.city if user else None)
    effective_diet = user.diet if user else None
    if jain_friendly:
        effective_diet = "jain"
    elif vegetarian and effective_diet in (None, "nonveg", "eggetarian"):
        effective_diet = "veg"
    effective_allergens = _effective_allergens(user, exclude_allergens)

    q = db.query(Dish).join(Restaurant)
    if effective_city:
        q = q.filter(Restaurant.city.ilike(effective_city.strip()))
    if cuisine:
        q = q.filter(Restaurant.cuisine.ilike(f"%{cuisine.strip()}%"))
    if open_only:
        q = q.filter(Restaurant.is_open.is_(True))

    dishes = q.order_by(Dish.rating.desc(), Dish.price.asc()).all()
    matched = [
        _dish_to_out(d)
        for d in dishes
        if _dish_matches_filters(
            d,
            diet=effective_diet,
            allergens=effective_allergens,
            vegetarian=vegetarian,
            jain_friendly=jain_friendly,
            max_price=max_price,
            spice_level=spice_level,
            max_spice=max_spice,
            max_prep_minutes=max_prep_minutes,
            query=query,
        )
    ]
    total = len(matched)
    start = max(0, (page - 1) * page_size)
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "dishes": matched[start : start + page_size],
    }


def get_dish_by_id(db: Session, dish_id: str) -> DishOut:
    did = dish_id.strip().upper()
    d = db.get(Dish, did)
    if d is None:
        raise CommerceError(f"Dish '{dish_id}' not found.", code="NOT_FOUND", status_code=404)
    return _dish_to_out(d)


# ---------------- Cart & Confirmations ----------------

def _get_or_create_cart(db: Session, user: User) -> Cart:
    cart = (
        db.query(Cart)
        .options(joinedload(Cart.items).joinedload(CartItem.dish), joinedload(Cart.restaurant))
        .filter(Cart.user_id == user.id)
        .first()
    )
    if cart is None:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.commit()
        db.refresh(cart)
    return cart


def _invalidate_user_confirmations(db: Session, user_id: str) -> None:
    db.execute(
        update(OrderConfirmation)
        .where(
            OrderConfirmation.user_id == user_id,
            OrderConfirmation.consumed_at.is_(None),
            OrderConfirmation.is_invalidated.is_(False),
        )
        .values(is_invalidated=True)
    )


def _compute_pricing(subtotal: float) -> Tuple[float, float, float]:
    settings = get_settings()
    if subtotal <= 0:
        return 0.0, 0.0, 0.0
    delivery_fee = 0.0 if subtotal >= settings.FREE_DELIVERY_THRESHOLD else float(settings.BASE_DELIVERY_FEE)
    tax_amount = round(subtotal * float(settings.TAX_RATE), 2)
    total = round(subtotal + delivery_fee + tax_amount, 2)
    return delivery_fee, tax_amount, total


def _build_cart_out(
    db: Session,
    user: User,
    cart: Cart,
    *,
    override_lat: Optional[float] = None,
    override_lng: Optional[float] = None,
) -> CartOut:
    items_out: List[CartItemOut] = []
    warnings: List[str] = []
    subtotal = 0.0
    item_preps: List[Tuple[int, int]] = []

    for ci in cart.items:
        dish = ci.dish
        line_total = round(dish.price * ci.quantity, 2)
        subtotal += line_total
        item_preps.append((dish.prep_minutes, ci.quantity))

        ok, msg = validate_dish_for_user(dish, user)
        if not ok and msg:
            warnings.append(msg)

        items_out.append(
            CartItemOut(
                id=ci.id,
                dish_id=dish.id,
                dish_name=dish.name,
                veg_type=dish.veg_type,
                jain_friendly=dish.jain_friendly,
                spice_level=dish.spice_level,
                allergens=list(dish.allergens or []),
                quantity=ci.quantity,
                unit_price=dish.price,
                line_total=line_total,
                prep_minutes=dish.prep_minutes,
            )
        )

    subtotal = round(subtotal, 2)
    delivery_fee, tax_amount, total = _compute_pricing(subtotal)

    restaurant_name = cart.restaurant.name if cart.restaurant else None
    restaurant_is_open = cart.restaurant.is_open if cart.restaurant else None
    if cart.restaurant:
        is_open_ok, open_msg = check_restaurant_operating_status(cart.restaurant)
        if not is_open_ok and open_msg:
            warnings.append(open_msg)

    eta_minutes: Optional[int] = None
    eta_available = False
    eta_note: Optional[str] = None
    if cart.restaurant and items_out:
        u_lat = override_lat if override_lat is not None else user.lat
        u_lng = override_lng if override_lng is not None else user.lng
        eta = calculate_delivery_eta(
            cart.restaurant.lat,
            cart.restaurant.lng,
            u_lat,
            u_lng,
            item_preps,
        )
        eta_available = eta.eta_available
        eta_minutes = eta.eta_minutes
        eta_note = eta.note
        if not eta_available:
            warnings.append(eta.note)

    return CartOut(
        cart_id=cart.id,
        user_id=user.id,
        restaurant_id=cart.restaurant_id,
        restaurant_name=restaurant_name,
        restaurant_is_open=restaurant_is_open,
        items=items_out,
        item_count=sum(i.quantity for i in items_out),
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        tax_amount=tax_amount,
        total=total,
        eta_minutes=eta_minutes,
        eta_available=eta_available,
        eta_note=eta_note,
        warnings=warnings,
    )


def view_cart(db: Session, user: User) -> CartOut:
    cart = _get_or_create_cart(db, user)
    return _build_cart_out(db, user, cart)


def add_to_cart(
    db: Session,
    user: User,
    *,
    dish_id: str,
    quantity: int = 1,
    replace_existing_restaurant: bool = False,
    set_quantity: bool = False,
) -> CartOut:
    if set_quantity and quantity == 0:
        return remove_cart_item(db, user, item_id_or_dish_id=dish_id)
    if quantity < 1 or quantity > 50:
        raise CommerceError("Quantity must be between 1 and 50.", code="INVALID_QUANTITY")

    did = dish_id.strip().upper()
    dish = db.get(Dish, did)
    if dish is None:
        raise CommerceError(f"Dish '{dish_id}' not found.", code="NOT_FOUND", status_code=404)

    restaurant = db.get(Restaurant, dish.restaurant_id)
    if restaurant is None:
        raise CommerceError("Restaurant not found.", code="NOT_FOUND", status_code=404)

    is_open_ok, open_msg = check_restaurant_operating_status(restaurant)
    if not is_open_ok:
        raise CommerceError(open_msg or "Restaurant is closed.", code="RESTAURANT_CLOSED")

    is_safe, safety_msg = validate_dish_for_user(dish, user)
    if not is_safe:
        raise CommerceError(safety_msg or "Dish violates dietary or allergen restrictions.", code="SAFETY_VIOLATION")

    cart = _get_or_create_cart(db, user)
    if cart.items and cart.restaurant_id and cart.restaurant_id != restaurant.id:
        if not replace_existing_restaurant:
            raise CommerceError(
                f"Your cart currently contains items from {cart.restaurant.name if cart.restaurant else cart.restaurant_id}. Clear cart before adding dishes from {restaurant.name}.",
                code="RESTAURANT_MISMATCH",
            )
        for existing_item in list(cart.items):
            db.delete(existing_item)
        db.flush()
    elif replace_existing_restaurant and cart.items:
        for existing_item in list(cart.items):
            db.delete(existing_item)
        db.flush()

    cart.restaurant_id = restaurant.id
    existing = next((i for i in cart.items if i.dish_id == dish.id), None)
    if existing:
        existing.quantity = quantity if set_quantity else (existing.quantity + quantity)
        existing.unit_price = dish.price
        db.add(existing)
    else:
        db.add(
            CartItem(
                cart_id=cart.id,
                dish_id=dish.id,
                quantity=quantity,
                unit_price=dish.price,
            )
        )

    _invalidate_user_confirmations(db, user.id)
    db.commit()
    db.expire_all()
    return view_cart(db, user)


def update_cart_item(db: Session, user: User, *, item_id_or_dish_id: str, quantity: int) -> CartOut:
    cart = _get_or_create_cart(db, user)
    target = item_id_or_dish_id.strip()
    item = next(
        (i for i in cart.items if i.id == target or i.dish_id.upper() == target.upper()),
        None,
    )
    if item is None:
        raise CommerceError(f"Cart item '{item_id_or_dish_id}' not found.", code="NOT_FOUND", status_code=404)

    if quantity <= 0:
        db.delete(item)
        db.flush()
        remaining = db.query(CartItem).filter(CartItem.cart_id == cart.id).count()
        if remaining == 0:
            cart.restaurant_id = None
    else:
        if quantity > 50:
            raise CommerceError("Quantity cannot exceed 50.", code="INVALID_QUANTITY")
        item.quantity = quantity
        item.unit_price = item.dish.price
        db.add(item)

    _invalidate_user_confirmations(db, user.id)
    db.commit()
    db.expire_all()
    return view_cart(db, user)


def remove_cart_item(db: Session, user: User, *, item_id_or_dish_id: str) -> CartOut:
    return update_cart_item(db, user, item_id_or_dish_id=item_id_or_dish_id, quantity=0)


def clear_cart(db: Session, user: User) -> CartOut:
    cart = _get_or_create_cart(db, user)
    for item in list(cart.items):
        db.delete(item)
    cart.restaurant_id = None
    _invalidate_user_confirmations(db, user.id)
    db.commit()
    db.expire_all()
    return view_cart(db, user)


def _compute_cart_snapshot_and_hash(
    user: User,
    cart: Cart,
    *,
    delivery_address: str,
    delivery_lat: float,
    delivery_lng: float,
    eta_minutes: int,
    distance_km: float,
) -> Tuple[Dict[str, Any], str]:
    items_snap = []
    subtotal = 0.0
    for ci in sorted(cart.items, key=lambda x: x.dish_id):
        line_total = round(ci.dish.price * ci.quantity, 2)
        subtotal += line_total
        items_snap.append(
            {
                "dish_id": ci.dish_id,
                "dish_name": ci.dish.name,
                "quantity": ci.quantity,
                "unit_price": ci.dish.price,
                "line_total": line_total,
                "prep_minutes": ci.dish.prep_minutes,
            }
        )
    subtotal = round(subtotal, 2)
    delivery_fee, tax_amount, total = _compute_pricing(subtotal)
    snapshot = {
        "user_id": user.id,
        "restaurant_id": cart.restaurant_id,
        "restaurant_name": cart.restaurant.name if cart.restaurant else "",
        "items": items_snap,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "tax_amount": tax_amount,
        "total_amount": total,
        "delivery_address": delivery_address,
        "delivery_lat": round(delivery_lat, 5),
        "delivery_lng": round(delivery_lng, 5),
        "eta_minutes": eta_minutes,
        "distance_km": distance_km,
        "diet": user.diet,
        "allergens": sorted(user.allergens or []),
    }
    hash_basis = {
        "user_id": user.id,
        "restaurant_id": cart.restaurant_id,
        "items": [(i["dish_id"], i["quantity"], i["unit_price"]) for i in items_snap],
        "total_amount": total,
        "diet": user.diet,
        "allergens": sorted(user.allergens or []),
    }
    return snapshot, hash_payload(json.dumps(hash_basis, sort_keys=True))


def preview_order(
    db: Session,
    user: User,
    *,
    delivery_address: Optional[str] = None,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
) -> OrderPreviewOut:
    settings = get_settings()
    cart = _get_or_create_cart(db, user)
    if not cart.items or not cart.restaurant_id or not cart.restaurant:
        raise CommerceError("Your cart is empty. Add items before previewing an order.", code="EMPTY_CART")

    is_open_ok, open_msg = check_restaurant_operating_status(cart.restaurant)
    if not is_open_ok:
        raise CommerceError(open_msg or "Restaurant is closed.", code="RESTAURANT_CLOSED")

    for ci in cart.items:
        is_safe, safety_msg = validate_dish_for_user(ci.dish, user)
        if not is_safe:
            raise CommerceError(safety_msg or "Cart contains unsafe dish.", code="SAFETY_VIOLATION")

    eff_address = (delivery_address or user.delivery_address or "").strip()
    eff_lat = lat if lat is not None else user.lat
    eff_lng = lng if lng is not None else user.lng
    if (eff_lat is None or eff_lng is None) and eff_address:
        coords = geocode_address(eff_address, user.city)
        if coords:
            eff_lat, eff_lng = coords

    if eff_lat is None or eff_lng is None:
        raise CommerceError(
            "Delivery address or coordinates are required before calculating ETA and previewing your order.",
            code="MISSING_COORDINATES",
        )
    if not eff_address:
        eff_address = f"{user.city} ({eff_lat:.4f}, {eff_lng:.4f})"

    item_preps = [(ci.dish.prep_minutes, ci.quantity) for ci in cart.items]
    eta = calculate_delivery_eta(
        cart.restaurant.lat,
        cart.restaurant.lng,
        eff_lat,
        eff_lng,
        item_preps,
    )
    if not eta.eta_available or eta.eta_minutes is None or eta.distance_km is None:
        raise CommerceError(eta.note, code="ETA_UNAVAILABLE")

    snapshot, cart_hash = _compute_cart_snapshot_and_hash(
        user,
        cart,
        delivery_address=eff_address,
        delivery_lat=eff_lat,
        delivery_lng=eff_lng,
        eta_minutes=eta.eta_minutes,
        distance_km=eta.distance_km,
    )

    _invalidate_user_confirmations(db, user.id)

    conf_id = generate_confirmation_id()
    expires_at = _utcnow() + timedelta(seconds=int(settings.CONFIRMATION_TTL_SECONDS))
    total_amount = float(snapshot["total_amount"])
    requires_hv = total_amount > float(settings.HIGH_VALUE_THRESHOLD)

    conf = OrderConfirmation(
        id=conf_id,
        user_id=user.id,
        cart_snapshot=snapshot,
        cart_hash=cart_hash,
        total_amount=total_amount,
        requires_high_value_ack=requires_hv,
        high_value_acknowledged=False,
        expires_at=expires_at,
    )
    db.add(conf)
    db.commit()

    cart_out = _build_cart_out(db, user, cart, override_lat=eff_lat, override_lng=eff_lng)
    warnings = list(cart_out.warnings)
    if requires_hv:
        warnings.append(
            f"Order total ₹{total_amount:.2f} exceeds ₹{settings.HIGH_VALUE_THRESHOLD:.0f}. Explicit additional confirmation is required before placing."
        )
    if user.default_budget and total_amount > user.default_budget:
        warnings.append(
            f"Order total ₹{total_amount:.2f} exceeds your default budget of ₹{user.default_budget:.2f}."
        )

    return OrderPreviewOut(
        confirmation_id=conf_id,
        expires_at=expires_at,
        restaurant_id=cart.restaurant.id,
        restaurant_name=cart.restaurant.name,
        delivery_address=eff_address,
        items=cart_out.items,
        subtotal=snapshot["subtotal"],
        delivery_fee=snapshot["delivery_fee"],
        tax_amount=snapshot["tax_amount"],
        total_amount=total_amount,
        eta_minutes=eta.eta_minutes,
        distance_km=eta.distance_km,
        requires_high_value_confirmation=requires_hv,
        warnings=warnings,
        diet_and_allergen_verified=True,
    )


def _record_user_preferences(db: Session, user: User, restaurant: Restaurant, items: List[CartItem]) -> None:
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    if pref is None:
        pref = UserPreference(user_id=user.id)
        db.add(pref)
        db.flush()

    cuisines = dict(pref.favorite_cuisines or {})
    cuisines[restaurant.cuisine] = cuisines.get(restaurant.cuisine, 0) + 1
    pref.favorite_cuisines = cuisines

    rests = dict(pref.favorite_restaurants or {})
    rests[restaurant.id] = rests.get(restaurant.id, 0) + 1
    pref.favorite_restaurants = rests

    past_dishes = list(pref.past_dish_ids or [])
    for ci in items:
        if ci.dish_id not in past_dishes:
            past_dishes.append(ci.dish_id)
    pref.past_dish_ids = past_dishes[-30:]
    db.add(pref)


def place_order(
    db: Session,
    user: User,
    *,
    confirmation_id: str,
    confirm_high_value: bool = False,
) -> OrderOut:
    settings = get_settings()
    now = _utcnow()

    conf = (
        db.query(OrderConfirmation)
        .filter(OrderConfirmation.id == confirmation_id.strip())
        .first()
    )
    if conf is None or conf.user_id != user.id:
        raise CommerceError(
            "Invalid confirmation_id or confirmation does not belong to the authenticated user.",
            code="INVALID_CONFIRMATION",
            status_code=400,
        )
    if conf.consumed_at is not None:
        raise CommerceError(
            "This confirmation_id has already been used. Please generate a new order preview.",
            code="CONFIRMATION_CONSUMED",
            status_code=400,
        )
    if conf.is_invalidated:
        raise CommerceError(
            "This confirmation_id was invalidated because the cart changed. Please preview your order again.",
            code="CONFIRMATION_INVALIDATED",
            status_code=400,
        )
    if _ensure_aware(conf.expires_at) <= now:
        raise CommerceError(
            "This confirmation_id has expired. Please preview your order again.",
            code="CONFIRMATION_EXPIRED",
            status_code=400,
        )

    cart = _get_or_create_cart(db, user)
    if not cart.items or not cart.restaurant_id or not cart.restaurant:
        raise CommerceError("Cart is empty; cannot place order.", code="EMPTY_CART", status_code=400)

    is_open_ok, open_msg = check_restaurant_operating_status(cart.restaurant)
    if not is_open_ok:
        raise CommerceError(open_msg or "Restaurant is closed.", code="RESTAURANT_CLOSED", status_code=400)

    for ci in cart.items:
        is_safe, safety_msg = validate_dish_for_user(ci.dish, user)
        if not is_safe:
            raise CommerceError(safety_msg or "Cart contains unsafe dish.", code="SAFETY_VIOLATION", status_code=400)

    snap = conf.cart_snapshot
    _, current_hash = _compute_cart_snapshot_and_hash(
        user,
        cart,
        delivery_address=snap["delivery_address"],
        delivery_lat=snap["delivery_lat"],
        delivery_lng=snap["delivery_lng"],
        eta_minutes=snap["eta_minutes"],
        distance_km=snap["distance_km"],
    )
    if current_hash != conf.cart_hash:
        conf.is_invalidated = True
        db.add(conf)
        db.commit()
        raise CommerceError(
            "Cart contents or user restrictions changed after preview. Confirmation invalidated; please preview again.",
            code="CART_MODIFIED",
            status_code=400,
        )

    if conf.requires_high_value_ack and not (confirm_high_value or conf.high_value_acknowledged):
        raise CommerceError(
            f"HIGH_VALUE_CONFIRMATION_REQUIRED: Order total ₹{conf.total_amount:.2f} exceeds ₹{settings.HIGH_VALUE_THRESHOLD:.0f}. Explicit additional confirmation is required.",
            code="HIGH_VALUE_CONFIRMATION_REQUIRED",
            status_code=400,
        )

    # Atomic single-use consumption guard against concurrent requests
    result = db.execute(
        update(OrderConfirmation)
        .where(
            OrderConfirmation.id == conf.id,
            OrderConfirmation.user_id == user.id,
            OrderConfirmation.consumed_at.is_(None),
            OrderConfirmation.is_invalidated.is_(False),
        )
        .values(
            consumed_at=now,
            high_value_acknowledged=bool(confirm_high_value or conf.high_value_acknowledged),
        )
    )
    if result.rowcount != 1:
        db.rollback()
        raise CommerceError(
            "Confirmation already consumed or invalidated.",
            code="CONFIRMATION_RACE",
            status_code=409,
        )

    order_id = f"ord_{secrets.token_hex(6).upper()}"
    order = Order(
        id=order_id,
        user_id=user.id,
        restaurant_id=cart.restaurant.id,
        confirmation_id=conf.id,
        status="PLACED",
        subtotal=float(snap["subtotal"]),
        delivery_fee=float(snap["delivery_fee"]),
        tax_amount=float(snap["tax_amount"]),
        total_amount=float(snap["total_amount"]),
        eta_minutes=int(snap["eta_minutes"]),
        delivery_address=str(snap["delivery_address"]),
        delivery_lat=float(snap["delivery_lat"]),
        delivery_lng=float(snap["delivery_lng"]),
        created_at=now,
        updated_at=now,
    )
    db.add(order)
    db.flush()

    for ci in cart.items:
        db.add(
            OrderItem(
                order_id=order.id,
                dish_id=ci.dish_id,
                dish_name=ci.dish.name,
                quantity=ci.quantity,
                unit_price=ci.dish.price,
                total_price=round(ci.dish.price * ci.quantity, 2),
            )
        )

    db.add(
        OrderStatusHistory(
            order_id=order.id,
            status="PLACED",
            note="Order confirmed and placed with restaurant.",
            timestamp=now,
        )
    )

    _record_user_preferences(db, user, cart.restaurant, list(cart.items))

    # Clear cart after order creation
    for ci in list(cart.items):
        db.delete(ci)
    cart.restaurant_id = None
    db.add(cart)
    db.commit()

    return get_order(db, user, order.id)


def _order_to_out(order: Order) -> OrderOut:
    return OrderOut(
        id=order.id,
        user_id=order.user_id,
        restaurant_id=order.restaurant_id,
        restaurant_name=order.restaurant.name if order.restaurant else None,
        confirmation_id=order.confirmation_id,
        status=order.status,
        subtotal=order.subtotal,
        delivery_fee=order.delivery_fee,
        tax_amount=order.tax_amount,
        total_amount=order.total_amount,
        eta_minutes=order.eta_minutes,
        delivery_address=order.delivery_address,
        cancelled_reason=order.cancelled_reason,
        created_at=order.created_at,
        updated_at=order.updated_at,
        items=[OrderItemOut.model_validate(i) for i in order.items],
        status_history=[OrderStatusHistoryOut.model_validate(h) for h in order.status_history],
    )


def list_orders(db: Session, user: User) -> List[OrderOut]:
    orders = (
        db.query(Order)
        .options(
            joinedload(Order.items),
            joinedload(Order.status_history),
            joinedload(Order.restaurant),
        )
        .filter(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .all()
    )
    return [_order_to_out(o) for o in orders]


def get_order(db: Session, user: User, order_id: str) -> OrderOut:
    order = (
        db.query(Order)
        .options(
            joinedload(Order.items),
            joinedload(Order.status_history),
            joinedload(Order.restaurant),
        )
        .filter(Order.id == order_id.strip(), Order.user_id == user.id)
        .first()
    )
    if order is None:
        raise CommerceError(
            f"Order '{order_id}' not found for this user.",
            code="NOT_FOUND",
            status_code=404,
        )
    return _order_to_out(order)


def cancel_order(db: Session, user: User, order_id: str, reason: str = "Cancelled by customer") -> Dict[str, Any]:
    order = (
        db.query(Order)
        .options(joinedload(Order.status_history), joinedload(Order.restaurant), joinedload(Order.items))
        .filter(Order.id == order_id.strip(), Order.user_id == user.id)
        .first()
    )
    if order is None:
        raise CommerceError(
            f"Order '{order_id}' not found for this user.",
            code="NOT_FOUND",
            status_code=404,
        )

    cancellable_states = {"PLACED", "ACCEPTED", "PREPARING"}
    if order.status == "CANCELLED":
        return {
            "cancelled": False,
            "reason": "Order is already cancelled.",
            "order": _order_to_out(order),
        }
    if order.status not in cancellable_states:
        return {
            "cancelled": False,
            "reason": f"Order cannot be cancelled once it is {order.status}.",
            "order": _order_to_out(order),
        }

    now = _utcnow()
    order.status = "CANCELLED"
    order.cancelled_reason = reason
    order.updated_at = now
    db.add(
        OrderStatusHistory(
            order_id=order.id,
            status="CANCELLED",
            note=reason,
            timestamp=now,
        )
    )
    db.commit()
    db.refresh(order)
    return {
        "cancelled": True,
        "reason": reason,
        "order": _order_to_out(order),
    }


# ---------------- Good-to-Have & Bonus Services ----------------

def get_user_preferences_summary(db: Session, user: User) -> Dict[str, Any]:
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    if pref is None:
        return {
            "favorite_cuisines": {},
            "favorite_restaurants": {},
            "past_dish_ids": [],
        }
    return {
        "favorite_cuisines": pref.favorite_cuisines or {},
        "favorite_restaurants": pref.favorite_restaurants or {},
        "past_dish_ids": pref.past_dish_ids or [],
    }


def clear_user_preferences(db: Session, user: User) -> Dict[str, Any]:
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    if pref:
        pref.favorite_cuisines = {}
        pref.favorite_restaurants = {}
        pref.past_dish_ids = []
        db.add(pref)
        db.commit()
    return {"cleared": True}


def get_contextual_recommendations(db: Session, user: User, hour_ist: Optional[int] = None) -> Dict[str, Any]:
    """Time-of-day meal slot recommendations respecting user's diet & allergen profile."""
    from datetime import timedelta as td
    ist_now = _utcnow() + td(hours=5, minutes=30)
    hr = hour_ist if hour_ist is not None else ist_now.hour

    if 6 <= hr < 11:
        slot = "Breakfast"
        cuisines = ["South Indian", "Healthy"]
        max_spice = 3
    elif 11 <= hr < 16:
        slot = "Lunch"
        cuisines = ["North Indian", "Biryani", "South Indian"]
        max_spice = 4
    elif 16 <= hr < 19:
        slot = "Evening Snacks"
        cuisines = ["Street Food", "Desserts", "South Indian"]
        max_spice = 4
    else:
        slot = "Dinner"
        cuisines = ["North Indian", "Biryani", "Chinese", "Seafood"]
        max_spice = 5

    res = search_restaurants(
        db,
        user=user,
        city=user.city,
        max_spice=max_spice,
        open_only=True,
        page_size=20,
    )
    prioritized = [r for r in res["restaurants"] if r.cuisine in cuisines]
    if not prioritized:
        prioritized = res["restaurants"]
    return {
        "meal_slot": slot,
        "recommended_cuisines": cuisines,
        "restaurants": prioritized[:6],
    }


def create_group_order(db: Session, user: User, title: str, restaurant_id: Optional[str] = None) -> Dict[str, Any]:
    share_code = f"GRP-{secrets.token_hex(3).upper()}"
    rid = restaurant_id.strip().upper() if restaurant_id else None
    if rid and db.get(Restaurant, rid) is None:
        raise CommerceError(f"Restaurant '{rid}' not found.", code="NOT_FOUND", status_code=404)
    session = GroupOrderSession(
        share_code=share_code,
        host_user_id=user.id,
        restaurant_id=rid,
        title=title,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return get_group_order(db, share_code)


def get_group_order(db: Session, share_code: str) -> Dict[str, Any]:
    session = (
        db.query(GroupOrderSession)
        .options(joinedload(GroupOrderSession.items).joinedload(GroupOrderItem.dish))
        .filter(GroupOrderSession.share_code == share_code.strip().upper())
        .first()
    )
    if session is None:
        raise CommerceError("Group order session not found.", code="NOT_FOUND", status_code=404)
    items = []
    subtotal = 0.0
    for gi in session.items:
        line_total = round(gi.dish.price * gi.quantity, 2)
        subtotal += line_total
        items.append(
            {
                "id": gi.id,
                "participant_name": gi.participant_name,
                "dish_id": gi.dish_id,
                "dish_name": gi.dish.name,
                "veg_type": gi.dish.veg_type,
                "quantity": gi.quantity,
                "unit_price": gi.dish.price,
                "line_total": line_total,
            }
        )
    return {
        "id": session.id,
        "share_code": session.share_code,
        "title": session.title,
        "restaurant_id": session.restaurant_id,
        "status": session.status,
        "items": items,
        "subtotal": round(subtotal, 2),
    }


def add_group_order_item(
    db: Session,
    share_code: str,
    *,
    participant_name: str,
    dish_id: str,
    quantity: int,
) -> Dict[str, Any]:
    session = (
        db.query(GroupOrderSession)
        .filter(GroupOrderSession.share_code == share_code.strip().upper())
        .first()
    )
    if session is None:
        raise CommerceError("Group order session not found.", code="NOT_FOUND", status_code=404)
    if session.status != "OPEN":
        raise CommerceError("Group order session is closed.", code="GROUP_CLOSED")

    dish = db.get(Dish, dish_id.strip().upper())
    if dish is None:
        raise CommerceError("Dish not found.", code="NOT_FOUND", status_code=404)
    restaurant = db.get(Restaurant, dish.restaurant_id)
    if restaurant is None or not restaurant.is_open:
        raise CommerceError("Restaurant is closed.", code="RESTAURANT_CLOSED")

    if session.restaurant_id is None:
        session.restaurant_id = dish.restaurant_id
    elif session.restaurant_id != dish.restaurant_id:
        raise CommerceError(
            f"Group order is locked to restaurant {session.restaurant_id}.",
            code="RESTAURANT_MISMATCH",
        )

    db.add(
        GroupOrderItem(
            session_id=session.id,
            participant_name=participant_name.strip(),
            dish_id=dish.id,
            quantity=quantity,
        )
    )
    db.commit()
    return get_group_order(db, session.share_code)


def import_group_order_to_cart(db: Session, user: User, share_code: str) -> CartOut:
    session = (
        db.query(GroupOrderSession)
        .options(joinedload(GroupOrderSession.items).joinedload(GroupOrderItem.dish))
        .filter(GroupOrderSession.share_code == share_code.strip().upper())
        .first()
    )
    if session is None:
        raise CommerceError("Group order session not found.", code="NOT_FOUND", status_code=404)
    if session.host_user_id != user.id:
        raise CommerceError("Only the group host can import items to checkout cart.", code="FORBIDDEN", status_code=403)
    if not session.items:
        raise CommerceError("Group order has no items yet.", code="EMPTY_GROUP")

    clear_cart(db, user)
    for gi in session.items:
        add_to_cart(db, user, dish_id=gi.dish_id, quantity=gi.quantity)
    return view_cart(db, user)
