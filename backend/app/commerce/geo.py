from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from app.core.config import get_settings

# Representative city-center coordinates matching the 6 dataset cities
CITY_CENTROIDS: Dict[str, Tuple[float, float]] = {
    "bengaluru": (12.9716, 77.5946),
    "bangalore": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "new delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "pune": (18.5204, 73.8567),
}

# Common neighborhood coordinates for realistic address geocoding
NEIGHBORHOOD_COORDS: Dict[str, Tuple[float, float, str]] = {
    "indiranagar": (12.9784, 77.6408, "Bengaluru"),
    "koramangala": (12.9352, 77.6245, "Bengaluru"),
    "whitefield": (12.9698, 77.7500, "Bengaluru"),
    "jayanagar": (12.9308, 77.5838, "Bengaluru"),
    "mg road": (12.9756, 77.6066, "Bengaluru"),
    "bandra": (19.0596, 72.8295, "Mumbai"),
    "andheri": (19.1136, 72.8697, "Mumbai"),
    "colaba": (18.9067, 72.8147, "Mumbai"),
    "powai": (19.1176, 72.9060, "Mumbai"),
    "connaught place": (28.6315, 77.2167, "Delhi"),
    "hauz khas": (28.5494, 77.2001, "Delhi"),
    "saket": (28.5245, 77.2066, "Delhi"),
    "banjara hills": (17.4156, 78.4347, "Hyderabad"),
    "jubilee hills": (17.4326, 78.4071, "Hyderabad"),
    "hitech city": (17.4435, 78.3772, "Hyderabad"),
    "t nagar": (13.0418, 80.2341, "Chennai"),
    "adyar": (13.0012, 80.2565, "Chennai"),
    "anna nagar": (13.0850, 80.2101, "Chennai"),
    "koregaon park": (18.5362, 73.8940, "Pune"),
    "kothrud": (18.5074, 73.8077, "Pune"),
    "hinjewadi": (18.5913, 73.7389, "Pune"),
}


def get_city_centroid(city: Optional[str]) -> Optional[Tuple[float, float]]:
    if not city:
        return None
    return CITY_CENTROIDS.get(city.strip().lower())


def geocode_address(address: Optional[str], city: Optional[str] = None) -> Optional[Tuple[float, float]]:
    """Resolve approximate coordinates from known neighborhoods or city name."""
    if address:
        lowered = address.lower()
        for area, (lat, lng, _) in NEIGHBORHOOD_COORDS.items():
            if area in lowered:
                return (lat, lng)
        for c_name, coords in CITY_CENTROIDS.items():
            if c_name in lowered:
                return coords
        if city:
            return get_city_centroid(city)
    return None


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Compute great-circle distance in kilometers using the Haversine formula."""
    earth_radius_km = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)
    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(earth_radius_km * c, 2)


@dataclass
class EtaBreakdown:
    eta_available: bool
    eta_minutes: Optional[int]
    distance_km: Optional[float]
    prep_minutes: Optional[int]
    travel_minutes: Optional[int]
    overhead_minutes: int
    note: str


def compute_cart_prep_minutes(item_preps: list[tuple[int, int]]) -> int:
    """Compute parallel kitchen prep time for a cart of (prep_minutes, quantity) items.

    Kitchen stations prepare dishes concurrently, so total prep is driven by the
    slowest dish plus a bounded packaging/plating overhead for extra items.
    """
    if not item_preps:
        return 0
    max_prep = max(p for p, _ in item_preps)
    total_units = sum(q for _, q in item_preps)
    extra_overhead = min(10, max(0, total_units - 1) * 2)
    return int(max_prep + extra_overhead)


def calculate_delivery_eta(
    restaurant_lat: float,
    restaurant_lng: float,
    user_lat: Optional[float],
    user_lng: Optional[float],
    item_preps: list[tuple[int, int]],
) -> EtaBreakdown:
    settings = get_settings()
    if user_lat is None or user_lng is None:
        return EtaBreakdown(
            eta_available=False,
            eta_minutes=None,
            distance_km=None,
            prep_minutes=compute_cart_prep_minutes(item_preps) if item_preps else None,
            travel_minutes=None,
            overhead_minutes=settings.DELIVERY_OVERHEAD_MINUTES,
            note="Delivery coordinates unavailable. Please provide your delivery address or coordinates for a distance-based ETA.",
        )

    dist = haversine_km(restaurant_lat, restaurant_lng, user_lat, user_lng)
    speed = max(5.0, float(settings.AVG_DELIVERY_SPEED_KMPH))
    raw_travel = (dist / speed) * 60.0
    travel_mins = max(2, math.ceil(raw_travel))
    prep_mins = compute_cart_prep_minutes(item_preps)
    overhead = int(settings.DELIVERY_OVERHEAD_MINUTES)
    total_eta = prep_mins + travel_mins + overhead

    return EtaBreakdown(
        eta_available=True,
        eta_minutes=total_eta,
        distance_km=dist,
        prep_minutes=prep_mins,
        travel_minutes=travel_mins,
        overhead_minutes=overhead,
        note=f"{prep_mins}m prep + {travel_mins}m travel ({dist} km at {speed:.0f} km/h) + {overhead}m handover",
    )
