"""Seed the Twiggy Genie database idempotently from dataset/."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.database.seed import ensure_db_initialized_and_seeded, seed_database
from app.database.session import Base, SessionLocal, engine


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        stats = seed_database(db, dataset_dir=ROOT_DIR / "dataset")
        print("Seeding completed:", stats)
        assert stats["restaurants_total"] == 120, f"Expected 120 restaurants, got {stats['restaurants_total']}"
        assert stats["dishes_total"] == 3000, f"Expected 3000 dishes, got {stats['dishes_total']}"
    finally:
        db.close()


if __name__ == "__main__":
    main()
