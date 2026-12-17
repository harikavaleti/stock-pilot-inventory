import os

# Point the app's own engine at memory before it is imported, so nothing in the
# test run can ever create or touch the real database file.
os.environ["STOCKPILOT_DB"] = ":memory:"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client():
    # A fresh in-memory database per test; StaticPool keeps one shared connection.
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def make_product(client):
    def _make(sku: str, price_cents: int = 1000, stock: int = 10, name: str | None = None):
        r = client.post(
            "/products",
            json={"sku": sku, "name": name or f"Product {sku}", "price_cents": price_cents, "stock": stock},
        )
        assert r.status_code == 201, r.text
        return r.json()

    return _make
