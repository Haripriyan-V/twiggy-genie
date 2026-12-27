from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional


EXPLICIT_CONFIRM_PATTERNS = [
    re.compile(r"\b(yes|yeah|yep|yup|confirm|confirmed|go ahead|place\s+(the\s+|my\s+)?order|proceed|book\s+it|do\s+it|approved|approve)\b", re.IGNORECASE),
    re.compile(r"^(ok|okay|sure|haan|ha|hanji|kar\s*do|place\s*it)$", re.IGNORECASE),
]

NON_CONFIRM_WORDS = re.compile(
    r"\b(maybe|what\s+if|show\s+me|preview|just\s+checking|not\s+sure|cancel|wait|hold\s+on|don'?t\s+place)\b",
    re.IGNORECASE,
)

HINDI_ENGLISH_NUMBERS = {
    "ek": 1,
    "one": 1,
    "do": 2,
    "two": 2,
    "for two": 2,
    "teen": 3,
    "three": 3,
    "char": 4,
    "four": 4,
    "paanch": 5,
    "five": 5,
    "ten": 10,
    "das": 10,
}

CUISINES = [
    "South Indian",
    "North Indian",
    "Chinese",
    "Biryani",
    "Street Food",
    "Healthy",
    "Desserts",
    "Seafood",
]

CITIES = ["Bengaluru", "Bangalore", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"]


def is_explicit_order_confirmation(text: str) -> bool:
    cleaned = (text or "").strip()
    if not cleaned:
        return False
    if NON_CONFIRM_WORDS.search(cleaned):
        return False
    # Initial ordering commands like "order paneer biryani" are NOT checkout confirmation
    if re.match(r"^\s*(order|get\s+me|i\s+want|mujhe|find|search|show)\b", cleaned, re.IGNORECASE):
        # Unless it explicitly says "confirm and place my order" / "yes, place my order"
        if not re.search(r"\b(yes|confirm|place\s+(the|my)\s+order|go\s+ahead)\b", cleaned, re.IGNORECASE):
            return False
    return any(p.search(cleaned) for p in EXPLICIT_CONFIRM_PATTERNS)


@dataclass
class ParsedIntent:
    action: str = "order_search"  # order_search | update_qty | swap_dish | view_cart | preview | confirm_order | track_order | cancel_order | usual | clarify
    query: Optional[str] = None
    restaurant_query: Optional[str] = None
    cuisine: Optional[str] = None
    city: Optional[str] = None
    max_budget: Optional[float] = None
    max_eta: Optional[int] = None
    min_spice: Optional[int] = None
    max_spice: Optional[int] = None
    vegetarian: Optional[bool] = None
    jain_friendly: Optional[bool] = None
    exclude_allergens: List[str] = field(default_factory=list)
    quantity: Optional[int] = None
    order_id: Optional[str] = None
    clarification_reason: Optional[str] = None
    is_dessert: bool = False
    is_light: bool = False


def parse_user_intent(text: str, *, has_cart_items: bool = False, has_pending_confirmation: bool = False) -> ParsedIntent:
    raw = (text or "").strip()
    lower = raw.lower()
    intent = ParsedIntent()

    # Check order ID for track / cancel
    oid_match = re.search(r"\b(ord_[a-zA-Z0-9]+)\b", raw, re.IGNORECASE)
    if oid_match:
        intent.order_id = oid_match.group(1).upper()

    if re.search(r"\b(cancel|stop\s+my\s+order|abort\s+order)\b", lower):
        intent.action = "cancel_order"
        return intent

    if re.search(r"\b(track|status|where\s+is\s+my\s+order|order\s+update)\b", lower):
        intent.action = "track_order"
        return intent

    if re.search(r"\b(show|view|what'?s\s+in|check)\s+(my\s+)?cart\b", lower):
        intent.action = "view_cart"
        return intent

    if has_pending_confirmation and is_explicit_order_confirmation(raw):
        intent.action = "confirm_order"
        return intent

    if re.search(r"\b(preview|checkout|summary|total)\b", lower) and has_cart_items:
        intent.action = "preview"
        return intent

    # "your usual" / preference memory request
    if re.search(r"\b(my\s+usual|your\s+usual|usual\s+order|same\s+as\s+last\s+time)\b", lower):
        intent.action = "usual"
        m_rest = re.search(r"from\s+([a-zA-Z0-9\s']+?)[\?\.]*$", raw, re.IGNORECASE)
        if m_rest:
            intent.restaurant_query = m_rest.group(1).strip()
        return intent

    # Quantity update e.g. "make it two", "make it 3", "change quantity to 2"
    if re.search(r"\b(make\s+it|change\s+quantity|set\s+quantity|update\s+quantity)\b", lower):
        qty = _extract_quantity(lower)
        if not has_cart_items:
            intent.action = "clarify"
            intent.clarification_reason = "empty_cart_quantity"
            return intent
        intent.action = "update_qty"
        intent.quantity = qty or 2
        return intent

    # Swap dish e.g. "swap the paneer for something less spicy"
    if re.search(r"\b(swap|replace|change|instead\s+of|switch)\b", lower) and has_cart_items:
        intent.action = "swap_dish"
        if re.search(r"\b(less\s+spicy|mild|milder|not\s+spicy|kam\s+teekha)\b", lower):
            intent.max_spice = 2
        if re.search(r"\b(spicier|more\s+spicy)\b", lower):
            intent.min_spice = 4
        return intent

    # Ambiguous vague requests
    if re.fullmatch(r"(something\s+(nice|good|tasty|yummy)|anything|surprise\s+me|hungry|food|kuch\s+achha|kuch\s+bhi)[\.\!\?]*", lower):
        intent.action = "clarify"
        intent.clarification_reason = "vague_preference"
        return intent

    # Extract constraints (English + Hinglish)
    for c in CITIES:
        if c.lower() in lower:
            intent.city = "Bengaluru" if c.lower() == "bangalore" else c

    for cuisine in CUISINES:
        if cuisine.lower() in lower:
            intent.cuisine = cuisine
            break

    if re.search(r"\b(dessert|sweet|gulab|halwa|kheer|ice\s*cream|cake|brownie|payasam|jamun)\b", lower):
        intent.is_dessert = True
        if not intent.cuisine:
            intent.cuisine = "Desserts"

    # Budget: "under 300", "under ₹300", "300 ke andar", "below 350", "within 500"
    b_match = re.search(
        r"(?:under|below|within|less\s+than|max|upto|up\s+to)\s*₹?\s*(\d{2,5})|₹?\s*(\d{2,5})\s*(?:ke\s+andar|se\s+kam|tak)",
        lower,
    )
    if b_match:
        val = b_match.group(1) or b_match.group(2)
        intent.max_budget = float(val)

    # ETA: "in 30 minutes", "within 30 mins", "30 min mein"
    e_match = re.search(
        r"(?:in|within|under)\s*(\d{1,3})\s*(?:min|mins|minutes)|(\d{1,3})\s*(?:min|mins|minutes)\s*(?:mein|me)",
        lower,
    )
    if e_match:
        val = e_match.group(1) or e_match.group(2)
        intent.max_eta = int(val)

    # Spice level
    if re.search(r"\b(spicy|teekha|tikha|hot|mirchi)\b", lower) and not re.search(r"\b(less|not|non|no|mild|kam)\s+spicy\b", lower):
        intent.min_spice = 3
    elif re.search(r"\b(light|mild|less\s+spicy|not\s+spicy|kam\s+teekha)\b", lower):
        intent.max_spice = 2
        intent.is_light = True

    # Diet
    if re.search(r"\bjain\b", lower):
        intent.jain_friendly = True
    elif re.search(r"\b(veg|vegetarian|shakahari)\b", lower) and not re.search(r"\bnon[-\s]?veg\b", lower):
        intent.vegetarian = True

    # Allergens
    allergen_map = {
        "peanut": r"\bpeanuts?\b",
        "dairy": r"\b(dairy|milk|lactose)\b",
        "gluten": r"\b(gluten|wheat)\b",
        "soy": r"\b(soy|soya)\b",
        "shellfish": r"\b(shellfish|prawn|prawns|shrimp)\b",
        "egg": r"\beggs?\b",
        "tree_nut": r"\b(tree\s*nuts?|nuts|cashew|almond)\b",
    }
    for key, pat in allergen_map.items():
        if re.search(rf"(?:no|without|allergic\s+to|free|avoid|bina)\s+{pat}|{pat}\s+free", lower):
            intent.exclude_allergens.append(key)

    # Quantity
    qty = _extract_quantity(lower)
    if qty:
        intent.quantity = qty

    # Specific restaurant mention e.g. "from Spice House 7" or "from Chaat Hub 1" or R007
    rid_match = re.search(r"\b(R\d{3})\b", raw, re.IGNORECASE)
    if rid_match:
        intent.restaurant_query = rid_match.group(1).upper()
    else:
        from_match = re.search(r"\bfrom\s+([A-Za-z0-9\s']+?)(?:,|;|\.|whatever|please|$)", raw, re.IGNORECASE)
        if from_match:
            candidate = from_match.group(1).strip()
            if candidate and candidate.lower() not in ("the office", "home", "work"):
                intent.restaurant_query = candidate

    # Specific dish query keywords
    dish_keywords = [
        "paneer biryani", "chicken biryani", "egg fried rice", "fried rice",
        "prawn curry", "masala dosa", "dosa", "idli", "biryani", "paneer",
        "butter chicken", "hakka noodles", "noodles", "momos", "chole",
        "gulab jamun", "brownie", "pulao", "khichdi", "upma", "vada",
        "manchurian", "tikka", "curry", "paratha", "thali", "salad", "bowl",
    ]
    for dk in dish_keywords:
        if dk in lower:
            intent.query = dk
            break

    return intent


def _extract_quantity(lower: str) -> Optional[int]:
    m_num = re.search(r"\b(\d{1,2})\b", lower)
    if m_num:
        # Avoid confusing budget/ETA numbers with quantity
        num = int(m_num.group(1))
        if num <= 25:
            # Make sure it's not preceded by under/below/within or followed by min
            ctx = lower[max(0, m_num.start() - 12) : min(len(lower), m_num.end() + 12)]
            if not re.search(r"(under|below|within|₹|min|rs)", ctx):
                return num
    for word, val in HINDI_ENGLISH_NUMBERS.items():
        if re.search(rf"\b{re.escape(word)}\b", lower):
            return val
    return None
