import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch

from venruk.dashboard.models.db import Base, DBFinding, get_db
from venruk.dashboard.server import app


@pytest.fixture
def test_db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()

    db.add(DBFinding(
        id="old-1", scan_id="latest", finding_id="old-1", title="Old finding",
        severity="HIGH", category="SECURITY",
    ))
    db.commit()

    yield db
    db.close()


def test_f2_cors_no_wildcard():
    client = TestClient(app)
    response = client.options("/api/sync", headers={
        "Origin": "https://evil.com",
        "Access-Control-Request-Method": "GET",
    })
    assert response.headers.get("access-control-allow-origin") != "https://evil.com", "RED: Wildcard CORS allows evil.com"
    assert response.headers.get("access-control-allow-origin") != "*", "RED: Wildcard CORS explicitly returns *"


def test_f3_sync_transaction_safety(test_db, monkeypatch):
    """Sync errors must not delete existing dashboard rows."""
    app.dependency_overrides[get_db] = lambda: test_db
    client = TestClient(app)

    with patch("venruk.dashboard.server.sync_store_to_db") as mock_sync:
        mock_sync.return_value = {"status": "error", "message": "Simulated sync failure"}

        response = client.get("/api/sync")
        assert response.status_code == 200
        assert response.json()["status"] == "error"

    count = test_db.query(DBFinding).count()
    app.dependency_overrides.clear()
    assert count == 1, "Sync failure must not wipe existing dashboard findings"
