"""Verify dataset JSON/CSV consistency, IDs, foreign keys, and intents."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = ROOT_DIR / "dataset"


def main() -> None:
    with (DATASET_DIR / "restaurants.json").open("r", encoding="utf-8") as f:
        r_json = json.load(f)
    with (DATASET_DIR / "dishes.json").open("r", encoding="utf-8") as f:
        d_json = json.load(f)
    with (DATASET_DIR / "intents.json").open("r", encoding="utf-8") as f:
        intents = json.load(f)

    assert len(r_json) == 120, f"Expected 120 restaurants, got {len(r_json)}"
    assert len(d_json) == 3000, f"Expected 3000 dishes, got {len(d_json)}"
    assert len(intents) == 40, f"Expected 40 intents, got {len(intents)}"

    expected_r_ids = {f"R{i:03d}" for i in range(1, 121)}
    actual_r_ids = {r["id"] for r in r_json}
    assert actual_r_ids == expected_r_ids, "Restaurant IDs mismatch"

    expected_d_ids = {f"D{i:04d}" for i in range(1, 3001)}
    actual_d_ids = {d["id"] for d in d_json}
    assert actual_d_ids == expected_d_ids, "Dish IDs mismatch"

    for d in d_json:
        assert d["restaurant_id"] in actual_r_ids, f"Orphan dish {d['id']}"

    with (DATASET_DIR / "restaurants.csv").open("r", encoding="utf-8") as f:
        r_csv = list(csv.DictReader(f))
    with (DATASET_DIR / "dishes.csv").open("r", encoding="utf-8") as f:
        d_csv = list(csv.DictReader(f))
    assert len(r_csv) == 120
    assert len(d_csv) == 3000

    r_map = {r["id"]: r for r in r_json}
    for row in r_csv:
        assert row["id"] in r_map
        assert row["name"] == r_map[row["id"]]["name"]

    d_map = {d["id"]: d for d in d_json}
    for row in d_csv:
        csv_allergens = sorted([a.strip() for a in row["allergens"].split(";") if a.strip()])
        json_allergens = sorted(d_map[row["id"]]["allergens"])
        assert csv_allergens == json_allergens, f"Allergen mismatch for {row['id']}"

    print("Dataset verification PASSED:")
    print(f"  Restaurants: {len(r_json)} (R001..R120)")
    print(f"  Dishes:      {len(d_json)} (D0001..D3000)")
    print(f"  Intents:     {len(intents)}")
    print(f"  Cities:      {sorted({r['city'] for r in r_json})}")
    print(f"  Cuisines:    {sorted({r['cuisine'] for r in r_json})}")


if __name__ == "__main__":
    main()
