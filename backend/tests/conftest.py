from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB_PATH = BACKEND_DIR / "test_twiggy_genie.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["ORDER_SIMULATOR_ENABLED"] = "false"
os.environ["LLM_PROVIDER"] = "deterministic"
os.environ["CONFIRMATION_TTL_SECONDS"] = "300"

from app.core.config import get_settings

get_settings.cache_clear()

from app.database.seed import seed_database
from app.database.session import Base, SessionLocal, engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db, dataset_dir=ROOT_DIR / "dataset")
    finally:
        db.close()
    yield
    engine.dispose()
    for p in (TEST_DB_PATH, Path(str(TEST_DB_PATH) + "-wal"), Path(str(TEST_DB_PATH) + "-shm")):
        if p.exists():
            try:
                p.unlink()
            except OSError:
                pass


@pytest.fixture(scope="session")
def client(setup_test_db):
    with TestClient(app) as c:
        yield c
