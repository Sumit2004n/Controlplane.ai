import os
from pathlib import Path

db_path = Path(__file__).parent / "test_controlplane.db"
if db_path.exists():
    db_path.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
os.environ["DEMO_MODE"] = "true"
os.environ["LLM_API_KEY"] = ""
os.environ["AUTH_REQUIRED"] = "true"
os.environ["SECRET_KEY"] = "unit-test-secret-key"

import pytest
from fastapi.testclient import TestClient

from app.database.session import SessionLocal, engine
from app.main import app
from app.models import Base
from app.database.seed import seed_if_empty


@pytest.fixture(scope="session")
def client():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_if_empty(db)
    finally:
        db.close()
    with TestClient(app) as c:
        r = c.post("/api/auth/login", json={"email": "admin@meridian.example", "password": "ChangeMe!Admin"})
        assert r.status_code == 200, r.text
        yield c


@pytest.fixture()
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
