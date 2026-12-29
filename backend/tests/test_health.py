"""
Tests for health check and bill endpoints.

Uses a temporary SQLite database for testing.
"""
import pytest
import os
import sys
import tempfile
from pathlib import Path

# Add workspace root to path for imports
workspace_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(workspace_root))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.database import get_db
from app.models import Base


# Mark all tests as async
pytestmark = pytest.mark.anyio


@pytest.fixture
async def client():
    """Create a test client with a temporary database."""
    # Create a temporary database file
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        temp_db_path = f.name
    
    # Create engine pointing to temp database
    engine = create_engine(
        f"sqlite:///{temp_db_path}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    # Create session
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    async def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()
    
    # Override the dependency
    app.dependency_overrides[get_db] = override_get_db
    
    # Create async client
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    
    # Cleanup
    app.dependency_overrides.clear()
    engine.dispose()
    # Try to delete temp file, ignore if it fails (file in use)
    try:
        if os.path.exists(temp_db_path):
            os.unlink(temp_db_path)
    except Exception:
        pass


@pytest.mark.anyio
async def test_health_returns_200(client):
    """GET /health returns HTTP 200."""
    response = await client.get("/health")
    assert response.status_code == 200


@pytest.mark.anyio
async def test_health_response_shape(client):
    """Health response contains required keys."""
    response = await client.get("/health")
    data = response.json()
    
    assert "status" in data
    assert "version" in data
    assert "timestamp" in data


@pytest.mark.anyio
async def test_health_status_value(client):
    """Health status is 'healthy'."""
    response = await client.get("/health")
    data = response.json()
    
    assert data["status"] == "healthy"


@pytest.mark.anyio
async def test_bills_list_empty(client):
    """GET /bills returns empty list when no bills exist."""
    response = await client.get("/bills")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.anyio
async def test_bill_not_found(client):
    """GET /bills/9999 returns 404 for non-existent bill."""
    response = await client.get("/bills/9999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]