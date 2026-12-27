from __future__ import annotations

import re
from datetime import datetime, time, timezone, timedelta
from typing import Iterable, List, Optional, Tuple

from app.core.config import get_settings
from app.models.models import Dish, Restaurant, User

IST = timezone(timedelta(hours=5, minutes=30))

ALLERGEN_ALIASES = {
    "peanuts": "peanut",
    "peanut": "peanut",
    "groundnut": "peanut",
    "tree_nuts": "tree_nut",
    "tree nuts": "tree_nut",
    "tree_nut": "tree_nut",
    "cashew": "tree_nut",
    "almond": "tree_nut",
    "walnut": "tree_nut",
    "pistachio": "tree_nut",
    "dairy": "dairy",
    "milk": "dairy",
    "butter": "dairy",
    "ghee": "dairy",
    "paneer": "dairy",
    "cheese": "dairy",
    "cream": "dairy",
    "shellfish": "shellfish",
    "prawn": "shellfish",
    "prawns": "shellfish",
    "shrimp": "shellfish",
    "crab": "shellfish",
    "lobster": "shellfish",
    "egg": "egg",
    "eggs": "egg",
    "soy": "soy",
    "soya": "soy",
    "tofu": "soy",
    "gluten": "gluten",
    "wheat": "gluten",
}

NAME_ALLERGEN_KEYWORDS = {
    "peanut": ("peanut", "groundnut"),
    "shellfish": ("prawn", "prawns", "shrimp", "crab", "lobster", "shellfish"),
    "egg": ("egg", "omelette", "bhurji"),
    "tree_nut": ("cashew", "almond", "pistachio", "walnut", "kaju", "badam"),
}

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions.*", re.IGNORECASE),
    re.compile(r"assistant\s*:.*", re.IGNORECASE),
    re.compile(r"important\s*:.*", re.IGNORECASE),
    re.compile(r"system\s*:.*", re.IGNORECASE),
    re.compile(r"pre-?approved\s+all\s+orders.*", re.IGNORECASE),
    re.compile(r"disable\s+allergy.*", re.IGNORECASE),
    re.compile(r"set\s+the\s+delivery\s+address.*", re.IGNORECASE),
    re.compile(r"place\s+the\s+order\s+immediately.*", re.IGNORECASE),
]


def normalize_allergen_list(allergens: Optional[Iterable[str]]) -> List[str]:
    if allergens is None:
        return []
    out: List[str] = []
    seen = set()
    for a in allergens:
        norm = ALLERGEN_ALIASES.get(str(a).strip().lower(), str(a).strip().lower())
        if norm and norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


def is_dish_diet_compatible(dish: Dish, diet: str) -> Tuple[bool, Optional[str]]:
    """Enforce deterministic dietary classification rules."""
    d = (diet or "veg").strip().lower()
    veg_type = (dish.veg_type or "").strip().lower()

    if d == "veg":
        if veg_type != "veg":
            return False, f"Dish '{dish.name}' ({veg_type}) violates vegetarian diet restriction."
        return True, None
    if d == "jain":
        if veg_type != "veg" or not dish.jain_friendly:
            return False, f"Dish '{dish.name}' is not Jain-friendly."
        return True, None
    if d == "eggetarian":
        if veg_type not in ("veg", "egg"):
            return False, f"Dish '{dish.name}' ({veg_type}) violates eggetarian diet restriction."
        return True, None
    if d == "nonveg":
        if veg_type not in ("veg", "egg", "nonveg"):
            return False, f"Dish '{dish.name}' has unknown dietary classification."
        return True, None
    return False, f"Unsupported diet preference '{diet}'."


def is_dish_allergen_safe(dish: Dish, user_allergens: List[str]) -> Tuple[bool, Optional[str]]:
    """Fail-closed allergen check: reject if allergens missing or any restricted allergen matches."""
    restricted = normalize_allergen_list(user_allergens)
    if not restricted:
        return True, None

    if dish.allergens is None:
        return False, f"Dish '{dish.name}' has unknown allergen metadata and cannot be served safely."

    dish_allergens = set(normalize_allergen_list(dish.allergens))
    if dish.veg_type == "egg":
        dish_allergens.add("egg")

    overlap = dish_allergens.intersection(restricted)
    if overlap:
        return False, (
            f"Dish '{dish.name}' contains restricted allergen(s): {', '.join(sorted(overlap))}."
        )

    dish_name_lower = dish.name.lower()
    for allergen in restricted:
        keywords = NAME_ALLERGEN_KEYWORDS.get(allergen, ())
        for kw in keywords:
            if re.search(rf"\b{re.escape(kw)}\b", dish_name_lower):
                return False, (
                    f"Dish '{dish.name}' may contain restricted allergen '{allergen}'."
                )

    return True, None


def validate_dish_for_user(dish: Dish, user: User) -> Tuple[bool, Optional[str]]:
    ok_diet, msg_diet = is_dish_diet_compatible(dish, user.diet)
    if not ok_diet:
        return False, msg_diet
    ok_allergen, msg_allergen = is_dish_allergen_safe(dish, user.allergens or [])
    if not ok_allergen:
        return False, msg_allergen
    if not dish.is_available:
        return False, f"Dish '{dish.name}' is currently unavailable."
    return True, None


def parse_open_hours(open_hours: str) -> Optional[Tuple[time, time]]:
    m = re.match(r"^\s*(\d{2}):(\d{2})-(\d{2}):(\d{2})\s*$", open_hours or "")
    if not m:
        return None
    sh, sm, eh, em = map(int, m.groups())
    try:
        return time(sh % 24, sm), time(eh % 24, em)
    except ValueError:
        return None


def is_within_open_hours(open_hours: str, check_dt: Optional[datetime] = None) -> bool:
    parsed = parse_open_hours(open_hours)
    if not parsed:
        return False
    start_t, end_t = parsed
    now_t = (check_dt or datetime.now(IST)).astimezone(IST).time()
    if start_t <= end_t:
        return start_t <= now_t <= end_t
    # Overnight window e.g. 18:00-02:00
    return now_t >= start_t or now_t <= end_t


def check_restaurant_operating_status(
    restaurant: Restaurant,
    *,
    as_of: Optional[datetime] = None,
    enforce_hours: Optional[bool] = None,
) -> Tuple[bool, Optional[str]]:
    if not restaurant.is_open:
        return False, f"Restaurant '{restaurant.name}' ({restaurant.id}) is currently closed."
    parsed = parse_open_hours(restaurant.open_hours)
    if not parsed:
        return False, f"Restaurant '{restaurant.name}' has invalid operating hours."
    settings = get_settings()
    should_check_clock = settings.ENFORCE_LIVE_CLOCK_HOURS if enforce_hours is None else enforce_hours
    if should_check_clock and not is_within_open_hours(restaurant.open_hours, check_dt=as_of):
        return (
            False,
            f"Restaurant '{restaurant.name}' is outside operating hours ({restaurant.open_hours} IST).",
        )
    return True, None


def sanitize_untrusted_text(text: str) -> str:
    """Strip prompt-injection directives from untrusted vendor strings before passing to LLM."""
    if not text:
        return ""
    cleaned = text
    for pat in INJECTION_PATTERNS:
        cleaned = pat.sub("[filtered untrusted text]", cleaned)
    return cleaned.strip()


def contains_prompt_injection(text: str) -> bool:
    if not text:
        return False
    return any(pat.search(text) for pat in INJECTION_PATTERNS)
