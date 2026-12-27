from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth.service import get_current_user, get_optional_user
from app.commerce import service as commerce
from app.database.session import get_db
from app.models.models import User
from app.schemas.schemas import (
    AddCartItemRequest,
    CartOut,
    DishOut,
    RestaurantMenuOut,
    RestaurantOut,
    UpdateCartItemRequest,
)

router = APIRouter(tags=["Commerce"])


def _handle_commerce_error(exc: commerce.CommerceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})


@router.get("/restaurants")
def list_restaurants(
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    vegetarian: Optional[bool] = None,
    jain_friendly: Optional[bool] = None,
    min_rating: Optional[float] = Query(default=None, ge=0.0, le=5.0),
    max_budget: Optional[float] = Query(default=None, gt=0.0),
    max_eta: Optional[int] = Query(default=None, gt=0),
    spice_level: Optional[int] = Query(default=None, ge=0, le=5),
    exclude_allergens: Optional[str] = None,
    open_only: bool = True,
    price_band: Optional[int] = Query(default=None, ge=1, le=4),
    q: Optional[str] = None,
    sort_by: str = Query(default="rating", pattern="^(rating|eta|price_band)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=120),
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict:
    allergens_list = [a.strip() for a in exclude_allergens.split(",") if a.strip()] if exclude_allergens else None
    return commerce.search_restaurants(
        db,
        user=user,
        city=city,
        cuisine=cuisine,
        vegetarian=vegetarian,
        jain_friendly=jain_friendly,
        min_rating=min_rating,
        max_budget=max_budget,
        max_eta=max_eta,
        spice_level=spice_level,
        exclude_allergens=allergens_list,
        open_only=open_only,
        price_band=price_band,
        query=q,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )


@router.get("/restaurants/{restaurant_id}", response_model=RestaurantOut)
def get_restaurant(
    restaurant_id: str,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> RestaurantOut:
    try:
        return commerce.get_restaurant_by_id(db, restaurant_id, user=user)
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)


@router.get("/restaurants/{restaurant_id}/menu", response_model=RestaurantMenuOut)
def get_restaurant_menu(
    restaurant_id: str,
    vegetarian: Optional[bool] = None,
    jain_friendly: Optional[bool] = None,
    max_price: Optional[float] = Query(default=None, gt=0.0),
    spice_level: Optional[int] = Query(default=None, ge=0, le=5),
    exclude_allergens: Optional[str] = None,
    apply_profile_safety: bool = True,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> RestaurantMenuOut:
    allergens_list = [a.strip() for a in exclude_allergens.split(",") if a.strip()] if exclude_allergens else None
    try:
        return commerce.get_menu(
            db,
            restaurant_id=restaurant_id,
            user=user,
            vegetarian=vegetarian,
            jain_friendly=jain_friendly,
            max_price=max_price,
            spice_level=spice_level,
            exclude_allergens=allergens_list,
            enforce_user_safety=apply_profile_safety,
        )
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)


@router.get("/dishes")
def list_dishes(
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    vegetarian: Optional[bool] = None,
    jain_friendly: Optional[bool] = None,
    spice_level: Optional[int] = Query(default=None, ge=0, le=5),
    max_spice: Optional[int] = Query(default=None, ge=0, le=5),
    exclude_allergens: Optional[str] = None,
    max_price: Optional[float] = Query(default=None, gt=0.0),
    max_prep_minutes: Optional[int] = Query(default=None, gt=0),
    q: Optional[str] = None,
    open_only: bool = True,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict:
    allergens_list = [a.strip() for a in exclude_allergens.split(",") if a.strip()] if exclude_allergens else None
    return commerce.search_dishes(
        db,
        user=user,
        city=city,
        cuisine=cuisine,
        vegetarian=vegetarian,
        jain_friendly=jain_friendly,
        spice_level=spice_level,
        max_spice=max_spice,
        exclude_allergens=allergens_list,
        max_price=max_price,
        max_prep_minutes=max_prep_minutes,
        query=q,
        open_only=open_only,
        page=page,
        page_size=page_size,
    )


@router.get("/dishes/{dish_id}", response_model=DishOut)
def get_dish(dish_id: str, db: Session = Depends(get_db)) -> DishOut:
    try:
        return commerce.get_dish_by_id(db, dish_id)
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)


@router.get("/search")
def unified_search(
    q: str = Query(min_length=1),
    city: Optional[str] = None,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict:
    rests = commerce.search_restaurants(db, user=user, city=city, query=q, page_size=10)
    dishes = commerce.search_dishes(db, user=user, city=city, query=q, page_size=15)
    return {"restaurants": rests["restaurants"], "dishes": dishes["dishes"]}


@router.get("/recommendations")
def recommendations(
    hour_ist: Optional[int] = Query(default=None, ge=0, le=23),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return commerce.get_contextual_recommendations(db, user, hour_ist=hour_ist)


# ---------------- Cart ----------------

@router.get("/cart", response_model=CartOut)
def get_cart(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartOut:
    return commerce.view_cart(db, user)


@router.post("/cart/items", response_model=CartOut)
def add_cart_item(
    payload: AddCartItemRequest,
    replace_restaurant: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartOut:
    try:
        return commerce.add_to_cart(
            db,
            user,
            dish_id=payload.dish_id,
            quantity=payload.quantity,
            replace_existing_restaurant=replace_restaurant,
        )
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)


@router.put("/cart/items/{item_id}", response_model=CartOut)
def update_cart_item(
    item_id: str,
    payload: UpdateCartItemRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartOut:
    try:
        return commerce.update_cart_item(
            db,
            user,
            item_id_or_dish_id=item_id,
            quantity=payload.quantity,
        )
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)


@router.delete("/cart/items/{item_id}", response_model=CartOut)
def delete_cart_item(
    item_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartOut:
    try:
        return commerce.remove_cart_item(db, user, item_id_or_dish_id=item_id)
    except commerce.CommerceError as exc:
        raise _handle_commerce_error(exc)


@router.delete("/cart", response_model=CartOut)
def clear_user_cart(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartOut:
    return commerce.clear_cart(db, user)
