"""
Pytest configuration and fixtures for Invoice Intelligence tests.
"""
import io
import os
import sys
import tempfile
from pathlib import Path
from typing import Generator

import pytest
from PIL import Image, ImageDraw, ImageFont

# Add workspace root to path for imports
workspace_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(workspace_root))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.database import get_db
from app.models import Base


@pytest.fixture
def test_invoice_jpg(tmp_path) -> str:
    """
    Create a test invoice image as a JPEG file.
    
    Generates a white 400x300 image with black text "TEST INVOICE 001".
    Returns the path to the temporary file, which is cleaned up after the test.
    """
    # Create white image
    img = Image.new('RGB', (400, 300), color='white')
    
    # Draw text
    draw = ImageDraw.Draw(img)
    
    # Try to use a default font, fallback to default if not available
    try:
        # Try default font with larger size
        font = ImageFont.load_default()
    except Exception:
        font = None
    
    # Draw text on image
    text = "TEST INVOICE 001"
    draw.text((50, 130), text, fill='black', font=font)
    
    # Save to temp file
    temp_file = tmp_path / "test_invoice.jpg"
    img.save(temp_file, "JPEG")
    
    yield str(temp_file)
    
    # Cleanup happens automatically with tmp_path


@pytest.fixture
def test_invoice_png(tmp_path) -> str:
    """
    Create a test invoice image as a PNG file.
    
    Returns the path to the temporary file.
    """
    img = Image.new('RGB', (400, 300), color='white')
    draw = ImageDraw.Draw(img)
    text = "TEST INVOICE 001"
    draw.text((50, 130), text, fill='black')
    
    temp_file = tmp_path / "test_invoice.png"
    img.save(temp_file, "PNG")
    
    yield str(temp_file)


@pytest.fixture
def test_pdf_bytes() -> bytes:
    """
    Create minimal valid PDF content for testing.
    
    Returns PDF as bytes.
    """
    # Minimal valid PDF structure
    pdf_content = b"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>
endobj
4 0 obj
<< /Length 44 >>
stream
BT /F1 24 Tf 100 700 Td (TEST) Tj ET
endstream
endobj
xref
0 5
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000214 00000 n 
trailer
<< /Size 5 /Root 1 0 R >>
startxref
307
%%EOF"""
    return pdf_content


@pytest.fixture
def in_memory_db():
    """
    Create an in-memory SQLite database for testing.
    
    Returns a tuple of (engine, session_factory).
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    Base.metadata.create_all(bind=engine)
    
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    return engine, TestingSessionLocal


@pytest.fixture
def db_session(in_memory_db) -> Generator[Session, None, None]:
    """Provide a database session for tests."""
    _, TestingSessionLocal = in_memory_db
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
async def client(in_memory_db):
    """
    Create a test client with in-memory database.
    
    Uses dependency override to provide the test database.
    """
    engine, TestingSessionLocal = in_memory_db
    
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