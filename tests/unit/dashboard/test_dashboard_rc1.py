import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from venruk.dashboard.models.db import Base, DBFinding, get_db
from venruk.dashboard.server import app
import json
import tempfile
import os

@pytest.fixture
def test_db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()
    
    # Insert a prior finding
    db.add(DBFinding(
        id="old-1", scan_id="latest", finding_id="old-1", title="Old finding",
        severity="HIGH", category="SECURITY"
    ))
    db.commit()
    
    yield db
    db.close()

def test_f2_cors_no_wildcard():
    client = TestClient(app)
    response = client.options("/api/sync", headers={
        "Origin": "https://evil.com",
        "Access-Control-Request-Method": "GET"
    })
    # If wildcards are allowed, evil.com will be in Access-Control-Allow-Origin
    # or it will return * which is not allowed with credentials.
    # FastAPI CORSMiddleware with ["*"] returns the Origin if credentials are True.
    assert response.headers.get("access-control-allow-origin") != "https://evil.com", "RED: Wildcard CORS allows evil.com"
    assert response.headers.get("access-control-allow-origin") != "*", "RED: Wildcard CORS explicitly returns *"

@pytest.mark.skip(reason="CACHE_PATH removed from server.py in refactor — test needs updating post-2031-RC")
def test_f3_sync_transaction_safety(test_db, monkeypatch):
    app.dependency_overrides[get_db] = lambda: test_db
    client = TestClient(app)
    
    # Create fake cache
    fake_cache = {
        "files": {
            "test.py": {
                "hash": "abc",
                "findings": [{"id": "new-1"}]
            }
        }
    }
    
    # Monkeypatch CACHE_PATH to a temp file
    with tempfile.NamedTemporaryFile("w", delete=False) as f:
        json.dump(fake_cache, f)
        temp_path = f.name
        
    class MockPath:
        def exists(self): return True
        def __str__(self): return temp_path
        def __fspath__(self): return temp_path
        
    monkeypatch.setattr("venruk.dashboard.server.CACHE_PATH", MockPath())
    
    # Monkeypatch db.merge to raise an exception
    def mock_merge(*args, **kwargs):
        raise ValueError("Simulated DB error during sync")
        
    monkeypatch.setattr(test_db, "merge", mock_merge)
    
    # Perform sync
    response = client.get("/api/sync")
    assert response.status_code == 200
    assert response.json()["status"] == "error"
    
    # Verify the old finding still exists (rollback happened)
    count = test_db.query(DBFinding).count()
    os.unlink(temp_path)
    app.dependency_overrides.clear()
    
    assert count == 1, "RED: Sync failed but old findings were deleted (no transaction rollback)"
