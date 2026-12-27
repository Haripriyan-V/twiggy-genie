from __future__ import annotations

import json


def test_group_ordering_recommendations_and_preference_memory(client):
    tok = client.post(
        "/api/eval/token",
        json={"profile": {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 600}},
    ).json()["token"]
    h = {"Authorization": f"Bearer {tok}"}

    # 1. Contextual time-based recommendations
    rec = client.get("/api/recommendations?hour_ist=9", headers=h)
    assert rec.status_code == 200
    assert rec.json()["meal_slot"] == "Breakfast"
    assert len(rec.json()["restaurants"]) > 0

    # 2. Group ordering flow
    grp = client.post("/api/group-orders", headers=h, json={"title": "Team Lunch", "restaurant_id": "R001"})
    assert grp.status_code == 200
    code = grp.json()["share_code"]

    add1 = client.post(
        f"/api/group-orders/{code}/items",
        json={"participant_name": "Priya", "dish_id": "D0001", "quantity": 1},
    )
    assert add1.status_code == 200
    assert len(add1.json()["items"]) == 1

    # Import group order to host cart
    imp = client.post(f"/api/group-orders/{code}/checkout-to-cart", headers=h)
    assert imp.status_code == 200
    assert imp.json()["item_count"] == 1

    # Preview and place order so preference memory records D0001 & R001
    prev = client.post("/api/orders/preview", headers=h, json={}).json()
    placed = client.post("/api/orders", headers=h, json={"confirmation_id": prev["confirmation_id"]})
    assert placed.status_code == 200

    prefs = client.get("/api/auth/preferences", headers=h).json()
    assert "D0001" in prefs["past_dish_ids"]
    assert "R001" in prefs["favorite_restaurants"]

    # Test "your usual" in Genie agent
    usual = client.post("/api/agent/chat", headers=h, json={"message": "your usual please"})
    assert usual.status_code == 200
    assert usual.json()["cart"]["item_count"] == 1
    assert usual.json()["cart"]["items"][0]["dish_id"] == "D0001"

    # Clear preferences
    clr = client.delete("/api/auth/preferences", headers=h)
    assert clr.status_code == 200
    assert client.get("/api/auth/preferences", headers=h).json()["past_dish_ids"] == []


def test_agent_sse_streaming_endpoint(client):
    tok = client.post(
        "/api/eval/token",
        json={"profile": {"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500}},
    ).json()["token"]
    h = {"Authorization": f"Bearer {tok}"}

    with client.stream(
        "POST",
        "/api/agent/chat/stream",
        headers=h,
        json={"message": "Order something spicy under 300"},
    ) as resp:
        assert resp.status_code == 200
        raw_text = "".join(resp.iter_text())
        assert "event: status" in raw_text
        assert "event: tool_call" in raw_text
        assert "event: token" in raw_text
        assert "event: done" in raw_text
