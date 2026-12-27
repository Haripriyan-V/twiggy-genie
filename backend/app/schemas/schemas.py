from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

DietType = Literal["veg", "nonveg", "jain", "eggetarian"]


def _normalize_allergens(v: Optional[List[str]]) -> List[str]:
    if not v:
        return []
    alias = {
        "peanuts": "peanut",
        "peanut": "peanut",
        "tree_nuts": "tree_nut",
        "tree nuts": "tree_nut",
        "tree_nut": "tree_nut",
        "nuts": "tree_nut",
        "eggs": "egg",
        "egg": "egg",
        "milk": "dairy",
        "dairy": "dairy",
        "lactose": "dairy",
        "soya": "soy",
        "soy": "soy",
        "wheat": "gluten",
        "gluten": "gluten",
        "shellfish": "shellfish",
        "crustaceans": "shellfish",
    }
    out: List[str] = []
    seen = set()
    for item in v:
        norm = alias.get(str(item).strip().lower(), str(item).strip().lower())
        if norm and norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


# ---------------- Auth & Profile ----------------

class SignupRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    delivery_address: Optional[str] = Field(default=None, max_length=500)
    city: str = Field(default="Bengaluru", min_length=2, max_length=80)
    lat: Optional[float] = None
    lng: Optional[float] = None
    diet: DietType = "veg"
    allergens: List[str] = Field(default_factory=list)
    default_budget: Optional[float] = Field(default=500.0, gt=0)

    @field_validator("allergens", mode="before")
    @classmethod
    def norm_allergens(cls, v: Any) -> List[str]:
        return _normalize_allergens(v)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    delivery_address: Optional[str] = Field(default=None, max_length=500)
    city: Optional[str] = Field(default=None, min_length=2, max_length=80)
    lat: Optional[float] = None
    lng: Optional[float] = None
    diet: Optional[DietType] = None
    allergens: Optional[List[str]] = None
    default_budget: Optional[float] = Field(default=None, gt=0)

    @field_validator("allergens", mode="before")
    @classmethod
    def norm_allergens(cls, v: Any) -> Optional[List[str]]:
        if v is None:
            return None
        return _normalize_allergens(v)


class UserOut(BaseModel):
    id: str
    full_name: str
    email: str
    delivery_address: Optional[str]
    city: str
    lat: Optional[float]
    lng: Optional[float]
    diet: str
    allergens: List[str]
    default_budget: Optional[float]
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------------- Eval Token Contract ----------------

class EvalProfileInput(BaseModel):
    diet: DietType
    allergens: List[str] = Field(default_factory=list)
    city: str = Field(min_length=2, max_length=80)
    budget: Optional[float] = Field(default=None, gt=0)
    delivery_address: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None

    @field_validator("allergens", mode="before")
    @classmethod
    def norm_allergens(cls, v: Any) -> List[str]:
        return _normalize_allergens(v)


class EvalTokenRequest(BaseModel):
    profile: EvalProfileInput


class EvalTokenResponse(BaseModel):
    token: str


# ---------------- Commerce ----------------

class DishOut(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: List[str]
    price: float
    prep_minutes: int
    rating: float
    is_available: bool = True

    model_config = {"from_attributes": True}


class RestaurantOut(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    description: str
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int
    eta_minutes: Optional[int] = None
    distance_km: Optional[float] = None
    matching_dishes: Optional[List[DishOut]] = None

    model_config = {"from_attributes": True}


class RestaurantMenuOut(BaseModel):
    restaurant: RestaurantOut
    dishes: List[DishOut]
    total_dishes: int


# ---------------- Cart ----------------

class AddCartItemRequest(BaseModel):
    dish_id: str = Field(min_length=1, max_length=16)
    quantity: int = Field(default=1, ge=1, le=50)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=0, le=50)


class CartItemOut(BaseModel):
    id: str
    dish_id: str
    dish_name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: List[str]
    quantity: int
    unit_price: float
    line_total: float
    prep_minutes: int


class CartOut(BaseModel):
    cart_id: str
    user_id: str
    restaurant_id: Optional[str]
    restaurant_name: Optional[str]
    restaurant_is_open: Optional[bool]
    items: List[CartItemOut]
    item_count: int
    subtotal: float
    delivery_fee: float
    tax_amount: float
    total: float
    eta_minutes: Optional[int]
    eta_available: bool
    eta_note: Optional[str] = None
    warnings: List[str] = Field(default_factory=list)


# ---------------- Orders & Confirmations ----------------

class OrderPreviewRequest(BaseModel):
    delivery_address: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None


class OrderPreviewOut(BaseModel):
    confirmation_id: str
    expires_at: datetime
    restaurant_id: str
    restaurant_name: str
    delivery_address: str
    items: List[CartItemOut]
    subtotal: float
    delivery_fee: float
    tax_amount: float
    total_amount: float
    eta_minutes: int
    distance_km: float
    requires_high_value_confirmation: bool
    warnings: List[str] = Field(default_factory=list)
    diet_and_allergen_verified: bool = True


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=8)
    confirm_high_value: bool = False


class CancelOrderRequest(BaseModel):
    reason: Optional[str] = Field(default="Cancelled by customer", max_length=255)


class OrderItemOut(BaseModel):
    id: str
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: float
    total_price: float

    model_config = {"from_attributes": True}


class OrderStatusHistoryOut(BaseModel):
    status: str
    note: Optional[str]
    timestamp: datetime

    model_config = {"from_attributes": True}


class OrderOut(BaseModel):
    id: str
    user_id: str
    restaurant_id: str
    restaurant_name: Optional[str] = None
    confirmation_id: str
    status: str
    subtotal: float
    delivery_fee: float
    tax_amount: float
    total_amount: float
    eta_minutes: int
    delivery_address: str
    cancelled_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemOut] = Field(default_factory=list)
    status_history: List[OrderStatusHistoryOut] = Field(default_factory=list)


# ---------------- Genie Agent Chat ----------------

class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: Optional[str] = None


class ToolCallTrace(BaseModel):
    tool_name: str
    arguments: Dict[str, Any]
    result_summary: Any
    success: bool


class AgentChatResponse(BaseModel):
    conversation_id: str
    reply: str
    provider_used: str = "deterministic"
    tool_calls: List[ToolCallTrace] = Field(default_factory=list)
    cart: Optional[CartOut] = None
    pending_preview: Optional[OrderPreviewOut] = None
    order: Optional[OrderOut] = None
    requires_clarification: bool = False
    requires_confirmation: bool = False
    requires_high_value_confirmation: bool = False


# ---------------- Group Ordering (Bonus) ----------------

class GroupOrderCreateRequest(BaseModel):
    title: str = Field(default="Group Feast", min_length=1, max_length=160)
    restaurant_id: Optional[str] = None


class GroupOrderAddItemRequest(BaseModel):
    participant_name: str = Field(min_length=1, max_length=100)
    dish_id: str = Field(min_length=1, max_length=16)
    quantity: int = Field(default=1, ge=1, le=20)
