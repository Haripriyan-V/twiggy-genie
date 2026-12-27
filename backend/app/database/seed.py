from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import Base, SessionLocal, engine
from app.models.models import Dish, Restaurant


def parse_allergens(raw: Any) -> List[str]:
    """Normalize allergens from JSON list or CSV semicolon-separated string."""
    if raw is None:
        return []
    if isinstance(raw, list):
        items = [str(a).strip().lower() for a in raw if str(a).strip()]
    elif isinstance(raw, str):
        cleaned = raw.strip()
        if not cleaned:
            return []
        if cleaned.startswith("["):
            try:
                parsed = json.loads(cleaned)
                items = [str(a).strip().lower() for a in parsed if str(a).strip()]
            except json.JSONDecodeError:
                items = [a.strip().lower() for a in cleaned.split(";") if a.strip()]
        else:
            sep = ";" if ";" in cleaned else ","
            items = [a.strip().lower() for a in cleaned.split(sep) if a.strip()]
    else:
        return []
    # Deduplicate preserving order
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def load_restaurants_data(dataset_dir: Path) -> List[Dict[str, Any]]:
    json_path = dataset_dir / "restaurants.json"
    csv_path = dataset_dir / "restaurants.csv"
    if json_path.exists():
        with json_path.open("r", encoding="utf-8") as f:
            return json.load(f)
    if csv_path.exists():
        rows: List[Dict[str, Any]] = []
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                rows.append(
                    {
                        "id": row["id"],
                        "name": row["name"],
                        "city": row["city"],
                        "cuisine": row["cuisine"],
                        "description": row["description"],
                        "lat": float(row["lat"]),
                        "lng": float(row["lng"]),
                        "rating": float(row["rating"]),
                        "open_hours": row["open_hours"],
                        "is_open": str(row["is_open"]).strip().lower() == "true",
                        "price_band": int(row["price_band"]),
                    }
                )
        return rows
    raise FileNotFoundError(f"No restaurants.json or restaurants.csv found in {dataset_dir}")


def load_dishes_data(dataset_dir: Path) -> List[Dict[str, Any]]:
    json_path = dataset_dir / "dishes.json"
    csv_path = dataset_dir / "dishes.csv"
    if json_path.exists():
        with json_path.open("r", encoding="utf-8") as f:
            return json.load(f)
    if csv_path.exists():
        rows: List[Dict[str, Any]] = []
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                rows.append(
                    {
                        "id": row["id"],
                        "restaurant_id": row["restaurant_id"],
                        "name": row["name"],
                        "veg_type": row["veg_type"],
                        "jain_friendly": str(row["jain_friendly"]).strip().lower() == "true",
                        "spice_level": int(row["spice_level"]),
                        "allergens": parse_allergens(row.get("allergens", "")),
                        "price": float(row["price"]),
                        "prep_minutes": int(row["prep_minutes"]),
                        "rating": float(row["rating"]),
                    }
                )
        return rows
    raise FileNotFoundError(f"No dishes.json or dishes.csv found in {dataset_dir}")


def seed_database(db: Session, dataset_dir: Path | None = None) -> Dict[str, int]:
    """Idempotently seed all 120 restaurants and 3,000 dishes preserving exact IDs."""
    settings = get_settings()
    ds_dir = dataset_dir or Path(settings.DATASET_DIR)

    restaurants_data = load_restaurants_data(ds_dir)
    dishes_data = load_dishes_data(ds_dir)

    existing_rest_ids = {r[0] for r in db.query(Restaurant.id).all()}
    existing_dish_ids = {d[0] for d in db.query(Dish.id).all()}

    inserted_restaurants = 0
    updated_restaurants = 0
    restaurant_id_set = set()

    for r in restaurants_data:
        rid = str(r["id"]).strip()
        restaurant_id_set.add(rid)
        if rid in existing_rest_ids:
            obj = db.get(Restaurant, rid)
            if obj is not None:
                obj.name = r["name"]
                obj.city = r["city"]
                obj.cuisine = r["cuisine"]
                obj.description = r["description"]
                obj.lat = float(r["lat"])
                obj.lng = float(r["lng"])
                obj.rating = float(r["rating"])
                obj.open_hours = r["open_hours"]
                obj.is_open = bool(r["is_open"])
                obj.price_band = int(r["price_band"])
                updated_restaurants += 1
        else:
            db.add(
                Restaurant(
                    id=rid,
                    name=r["name"],
                    city=r["city"],
                    cuisine=r["cuisine"],
                    description=r["description"],
                    lat=float(r["lat"]),
                    lng=float(r["lng"]),
                    rating=float(r["rating"]),
                    open_hours=r["open_hours"],
                    is_open=bool(r["is_open"]),
                    price_band=int(r["price_band"]),
                )
            )
            inserted_restaurants += 1

    db.flush()

    inserted_dishes = 0
    updated_dishes = 0
    for d in dishes_data:
        did = str(d["id"]).strip()
        rid = str(d["restaurant_id"]).strip()
        if rid not in restaurant_id_set:
            raise ValueError(f"Dish {did} references unknown restaurant_id {rid}")
        allergens = parse_allergens(d.get("allergens"))
        if did in existing_dish_ids:
            obj = db.get(Dish, did)
            if obj is not None:
                obj.restaurant_id = rid
                obj.name = d["name"]
                obj.veg_type = str(d["veg_type"]).strip().lower()
                obj.jain_friendly = bool(d["jain_friendly"])
                obj.spice_level = int(d["spice_level"])
                obj.allergens = allergens
                obj.price = float(d["price"])
                obj.prep_minutes = int(d["prep_minutes"])
                obj.rating = float(d["rating"])
                updated_dishes += 1
        else:
            db.add(
                Dish(
                    id=did,
                    restaurant_id=rid,
                    name=d["name"],
                    veg_type=str(d["veg_type"]).strip().lower(),
                    jain_friendly=bool(d["jain_friendly"]),
                    spice_level=int(d["spice_level"]),
                    allergens=allergens,
                    price=float(d["price"]),
                    prep_minutes=int(d["prep_minutes"]),
                    rating=float(d["rating"]),
                    is_available=True,
                )
            )
            inserted_dishes += 1

    db.commit()
    return {
        "restaurants_total": db.query(Restaurant).count(),
        "dishes_total": db.query(Dish).count(),
        "restaurants_inserted": inserted_restaurants,
        "restaurants_updated": updated_restaurants,
        "dishes_inserted": inserted_dishes,
        "dishes_updated": updated_dishes,
    }


def ensure_db_initialized_and_seeded() -> Dict[str, int]:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        rest_count = db.query(Restaurant).count()
        dish_count = db.query(Dish).count()
        if rest_count == 120 and dish_count == 3000:
            return {
                "restaurants_total": rest_count,
                "dishes_total": dish_count,
                "restaurants_inserted": 0,
                "restaurants_updated": 0,
                "dishes_inserted": 0,
                "dishes_updated": 0,
            }
        return seed_database(db)
    finally:
        db.close()
