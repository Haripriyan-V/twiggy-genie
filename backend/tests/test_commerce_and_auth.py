from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.commerce.geo import haversine_km
from app.commerce.guardrails import is_within_open_hours
from app.database.session import SessionLocal
from app.models.models import Dish, Order, OrderConfirmation, Restaurant
from app.simulator.worker import advance_order_once


def _signup(client, email: str, diet: str = "veg", allergens=None, address="Indiranagar, Bengaluru"):
    res = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Test User",
            "email": email,
            "password": "Password123!",
            "delivery_address": address,
            "city": "Bengaluru",
            "diet": diet,
            "allergens": allergens or [],
            "default_budget": 500,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_dataset_seeded_and_ids_preserved(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["restaurants"] == 120
    assert body["dishes"] == 3000

    r1 = client.get("/api/restaurants/R001")
    assert r1.status_code == 200
    assert r1.json()["id"] == "R001"

    d1 = client.get("/api/dishes/D0001")
    assert d1.status_code == 200
    assert d1.json()["id"] == "D0001"
    assert d1.json()["restaurant_id"] == "R001"


def test_auth_signup_login_logout_profile(client):
    data = _signup(client, "alice@example.com", diet="veg", allergens=["peanut"])
    token = data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["diet"] == "veg"
    assert me.json()["allergens"] == ["peanut"]

    upd = client.put("/api/auth/profile", headers=headers, json={"diet": "jain", "default_budget": 800})
    assert upd.status_code == 200
    assert upd.json()["diet"] == "jain"
    assert upd.json()["default_budget"] == 800

    login = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "Password123!"})
    assert login.status_code == 200
    new_token = login.json()["access_token"]

    logout = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {new_token}"})
    assert logout.status_code == 200

    revoked = client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_token}"})
    assert revoked.status_code == 401


def test_eval_token_contract_all_diets(client):
    for diet in ("veg", "jain", "eggetarian", "nonveg"):
        res = client.post(
            "/api/eval/token",
            json={
                "profile": {
                    "diet": diet,
                    "allergens": ["peanut"],
                    "city": "Bengaluru",
                    "budget": 500,
                }
            },
        )
        assert res.status_code == 200, res.text
        body = res.json()
        assert "token" in body and len(body["token"]) > 20

        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {body['token']}"})
        assert me.status_code == 200
        assert me.json()["diet"] == diet
        assert me.json()["allergens"] == ["peanut"]
        assert me.json()["city"] == "Bengaluru"
        assert me.json()["default_budget"] == 500

    bad = client.post(
        "/api/eval/token",
        json={"profile": {"diet": "keto", "allergens": [], "city": "Bengaluru"}},
    )
    assert bad.status_code == 422


def test_haversine_eta_and_open_hours():
    d = haversine_km(12.9716, 77.5946, 13.04221, 77.61355)
    assert 7.0 < d < 9.0

    # Normal window 10:00-23:00
    ist = timezone(timedelta(hours=5, minutes=30))
    assert is_within_open_hours("10:00-23:00", datetime(2026, 1, 1, 14, 0, tzinfo=ist)) is True
    assert is_within_open_hours("10:00-23:00", datetime(2026, 1, 1, 8, 0, tzinfo=ist)) is False
    # Overnight window 18:00-02:00
    assert is_within_open_hours("18:00-02:00", datetime(2026, 1, 1, 23, 30, tzinfo=ist)) is True
    assert is_within_open_hours("18:00-02:00", datetime(2026, 1, 1, 1, 30, tzinfo=ist)) is True
    assert is_within_open_hours("18:00-02:00", datetime(2026, 1, 1, 12, 0, tzinfo=ist)) is False


def test_closed_restaurant_allergen_and_diet_protection(client):
    # Find a closed restaurant & its dish, plus an allergen dish, egg dish, nonveg dish
    db = SessionLocal()
    try:
        closed_rest = db.query(Restaurant).filter(Restaurant.is_open.is_(False)).first()
        closed_dish = db.query(Dish).filter(Dish.restaurant_id == closed_rest.id).first()

        open_rest_ids = [r.id for r in db.query(Restaurant).filter(Restaurant.is_open.is_(True)).all()]
        peanut_dish = db.query(Dish).filter(Dish.restaurant_id.in_(open_rest_ids)).all()
        peanut_dish = next(d for d in peanut_dish if "peanut" in (d.allergens or []))
        egg_dish = db.query(Dish).filter(Dish.restaurant_id.in_(open_rest_ids), Dish.veg_type == "egg").first()
        nonveg_dish = db.query(Dish).filter(Dish.restaurant_id.in_(open_rest_ids), Dish.veg_type == "nonveg").first()
        veg_non_jain = db.query(Dish).filter(
            Dish.restaurant_id.in_(open_rest_ids), Dish.veg_type == "veg", Dish.jain_friendly.is_(False)
        ).first()
    finally:
        db.close()

    veg_tok = client.post(
        "/api/eval/token",
        json={"profile": {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru"}},
    ).json()["token"]
    h_veg = {"Authorization": f"Bearer {veg_tok}"}

    # Closed restaurant rejected
    r_closed = client.post("/api/cart/items", headers=h_veg, json={"dish_id": closed_dish.id, "quantity": 1})
    assert r_closed.status_code == 400
    assert r_closed.json()["detail"]["code"] == "RESTAURANT_CLOSED"

    # Peanut allergen rejected
    r_peanut = client.post("/api/cart/items", headers=h_veg, json={"dish_id": peanut_dish.id, "quantity": 1})
    assert r_peanut.status_code == 400
    assert r_peanut.json()["detail"]["code"] == "SAFETY_VIOLATION"

    # Egg rejected for veg
    r_egg = client.post("/api/cart/items", headers=h_veg, json={"dish_id": egg_dish.id, "quantity": 1})
    assert r_egg.status_code == 400

    # Nonveg rejected for veg
    r_nv = client.post("/api/cart/items", headers=h_veg, json={"dish_id": nonveg_dish.id, "quantity": 1})
    assert r_nv.status_code == 400

    # Eggetarian allows egg, rejects nonveg
    egg_tok = client.post(
        "/api/eval/token",
        json={"profile": {"diet": "eggetarian", "allergens": [], "city": "Bengaluru"}},
    ).json()["token"]
    h_egg = {"Authorization": f"Bearer {egg_tok}"}
    assert client.post("/api/cart/items", headers=h_egg, json={"dish_id": egg_dish.id, "quantity": 1}).status_code == 200
    assert client.post("/api/cart/items", headers=h_egg, json={"dish_id": nonveg_dish.id, "quantity": 1}).status_code == 400

    # Jain rejects non-jain veg
    jain_tok = client.post(
        "/api/eval/token",
        json={"profile": {"diet": "jain", "allergens": [], "city": "Bengaluru"}},
    ).json()["token"]
    assert (
        client.post(
            "/api/cart/items",
            headers={"Authorization": f"Bearer {jain_tok}"},
            json={"dish_id": veg_non_jain.id, "quantity": 1},
        ).status_code
        == 400
    )


def test_confirmation_security_expiry_reuse_modification_and_isolation(client):
    tok_a = client.post(
        "/api/eval/token",
        json={"profile": {"diet": "nonveg", "allergens": [], "city": "Bengaluru", "budget": 5000}},
    ).json()["token"]
    tok_b = client.post(
        "/api/eval/token",
        json={"profile": {"diet": "nonveg", "allergens": [], "city": "Bengaluru", "budget": 5000}},
    ).json()["token"]
    h_a = {"Authorization": f"Bearer {tok_a}"}
    h_b = {"Authorization": f"Bearer {tok_b}"}

    # Add D0001 (from R001)
    assert client.post("/api/cart/items", headers=h_a, json={"dish_id": "D0001", "quantity": 1}).status_code == 200

    # Cannot place with fake confirmation_id
    fake = client.post("/api/orders", headers=h_a, json={"confirmation_id": "conf_fake_12345678"})
    assert fake.status_code == 400

    # Preview
    prev = client.post("/api/orders/preview", headers=h_a, json={})
    assert prev.status_code == 200
    conf_id = prev.json()["confirmation_id"]

    # User B cannot use User A's confirmation
    cross = client.post("/api/orders", headers=h_b, json={"confirmation_id": conf_id})
    assert cross.status_code == 400

    # Modifying cart invalidates confirmation
    assert client.put("/api/cart/items/D0001", headers=h_a, json={"quantity": 2}).status_code == 200
    mod_place = client.post("/api/orders", headers=h_a, json={"confirmation_id": conf_id})
    assert mod_place.status_code == 400
    assert mod_place.json()["detail"]["code"] in ("CONFIRMATION_INVALIDATED", "CART_MODIFIED")

    # Preview again and test expiry
    prev2 = client.post("/api/orders/preview", headers=h_a, json={})
    conf_id2 = prev2.json()["confirmation_id"]
    db = SessionLocal()
    try:
        c = db.get(OrderConfirmation, conf_id2)
        c.expires_at = datetime.now(timezone.utc) - timedelta(seconds=10)
        db.commit()
    finally:
        db.close()

    exp_place = client.post("/api/orders", headers=h_a, json={"confirmation_id": conf_id2})
    assert exp_place.status_code == 400
    assert exp_place.json()["detail"]["code"] == "CONFIRMATION_EXPIRED"

    # Fresh preview -> place -> reuse rejected
    prev3 = client.post("/api/orders/preview", headers=h_a, json={})
    conf_id3 = prev3.json()["confirmation_id"]
    placed = client.post("/api/orders", headers=h_a, json={"confirmation_id": conf_id3})
    assert placed.status_code == 200
    order_id = placed.json()["id"]

    reuse = client.post("/api/orders", headers=h_a, json={"confirmation_id": conf_id3})
    assert reuse.status_code == 400

    # User B cannot view or cancel User A's order
    assert client.get(f"/api/orders/{order_id}", headers=h_b).status_code == 404
    assert client.post(f"/api/orders/{order_id}/cancel", headers=h_b).status_code == 404

    # Simulator transitions & cancellation rules
    db = SessionLocal()
    try:
        order_obj = db.get(Order, order_id)
        assert advance_order_once(db, order_obj) == "ACCEPTED"
        assert advance_order_once(db, order_obj) == "PREPARING"
        assert advance_order_once(db, order_obj) == "OUT_FOR_DELIVERY"
        db.commit()
    finally:
        db.close()

    # Cannot cancel once OUT_FOR_DELIVERY
    cancel_late = client.post(f"/api/orders/{order_id}/cancel", headers=h_a)
    assert cancel_late.status_code == 200
    assert cancel_late.json()["cancelled"] is False

    # Advance to DELIVERED and confirm terminal
    db = SessionLocal()
    try:
        order_obj = db.get(Order, order_id)
        assert advance_order_once(db, order_obj) == "DELIVERED"
        assert advance_order_once(db, order_obj) is None
        db.commit()
    finally:
        db.close()


def test_high_value_above_2000_requires_additional_confirm(client):
    tok = client.post(
        "/api/eval/token",
        json={"profile": {"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 5000}},
    ).json()["token"]
    h = {"Authorization": f"Bearer {tok}"}

    # D0001 price is 343 -> qty 7 = 2401 > 2000
    assert client.post("/api/cart/items", headers=h, json={"dish_id": "D0001", "quantity": 7}).status_code == 200
    prev = client.post("/api/orders/preview", headers=h, json={})
    assert prev.status_code == 200
    assert prev.json()["requires_high_value_confirmation"] is True
    conf_id = prev.json()["confirmation_id"]

    # Without confirm_high_value=true -> rejected
    blocked = client.post("/api/orders", headers=h, json={"confirmation_id": conf_id, "confirm_high_value": False})
    assert blocked.status_code == 400
    assert blocked.json()["detail"]["code"] == "HIGH_VALUE_CONFIRMATION_REQUIRED"

    # With confirm_high_value=true -> succeeds
    ok = client.post("/api/orders", headers=h, json={"confirmation_id": conf_id, "confirm_high_value": True})
    assert ok.status_code == 200
    assert ok.json()["total_amount"] > 2000


def test_missing_coordinates_blocks_eta_until_provided(client):
    res = client.post(
        "/api/auth/signup",
        json={
            "full_name": "No Coords",
            "email": "nocoords@example.com",
            "password": "Password123!",
            "city": "Bengaluru",
            "diet": "veg",
        },
    )
    assert res.status_code == 201
    h = {"Authorization": f"Bearer {res.json()['access_token']}"}
    assert client.post("/api/cart/items", headers=h, json={"dish_id": "D0001", "quantity": 1}).status_code == 200
    cart = client.get("/api/cart", headers=h).json()
    assert cart["eta_available"] is False
    assert cart["eta_minutes"] is None

    prev = client.post("/api/orders/preview", headers=h, json={})
    assert prev.status_code == 400
    assert prev.json()["detail"]["code"] == "MISSING_COORDINATES"
