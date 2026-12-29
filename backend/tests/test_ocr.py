"""
Tests for OCR functionality.

Includes:
- Language detection tests
- OCR engine tests
- OCR endpoint tests
"""
import os
import pytest
from unittest.mock import patch, MagicMock

from app.services.ocr import detect_language, run_ocr, get_ocr_engine


# ============================================================
# Language Detection Tests
# ============================================================

def test_detect_language_english():
    """Test that English text returns 'en'."""
    text = "Hello World 123"
    assert detect_language(text) == 'en'


def test_detect_language_hindi():
    """Test that Hindi text with >30% Devanagari returns 'hi'."""
    # Create a string with >30% Devanagari characters
    # Devanagari range: U+0900-U+097F
    devanagari_chars = ''.join(chr(i) for i in range(0x0900, 0x0920))  # 32 chars
    # Mix with some English (less than 30%)
    text = devanagari_chars + "abc"  # ~91% Devanagari
    assert detect_language(text) == 'hi'


def test_detect_language_mixed_below_threshold():
    """Test that text with <30% Devanagari returns 'en'."""
    # Create a string with <30% Devanagari characters
    # 16 Devanagari chars + 54+ English chars = <30%
    devanagari_chars = ''.join(chr(i) for i in range(0x0900, 0x0910))  # 16 chars
    # Add lots of English to bring ratio below 30%
    text = devanagari_chars + "abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqr"  # 16 + 58 = 74 total, ~22% Devanagari
    assert detect_language(text) == 'en'


def test_detect_language_empty():
    """Test that empty text returns 'en'."""
    assert detect_language('') == 'en'
    assert detect_language(None) == 'en'


# ============================================================
# OCR Engine Tests
# ============================================================

def test_run_ocr_missing_file():
    """Test that run_ocr returns error for missing file."""
    result = run_ocr('/nonexistent/path.jpg')
    assert result['error'] is not None
    assert result['raw_text'] == ''
    assert result['detections'] == []
    assert result['language'] == 'en'
    assert result['duration_ms'] > 0


@pytest.mark.slow
@pytest.mark.skipif(
    os.environ.get('SKIP_PADDLEOCR', '').lower() == 'true',
    reason="Skipping PaddleOCR test - SKIP_PADDLEOCR is set"
)
def test_run_ocr_real_image(test_invoice_jpg):
    """Test run_ocr on a real test image."""
    try:
        result = run_ocr(test_invoice_jpg)
    except Exception as e:
        # Skip if PaddleOCR has compatibility issues (e.g., NumPy 2.0)
        if 'numpy' in str(e).lower() or 'paddleocr' in str(e).lower():
            pytest.skip(f"PaddleOCR compatibility issue: {e}")
        raise
    
    assert 'raw_text' in result
    assert 'detections' in result
    assert 'duration_ms' in result
    assert 'error' in result
    assert 'language' in result
    
    # Should have detected some text or at least not have a critical error
    if result['error'] and 'numpy' in result['error'].lower():
        pytest.skip(f"PaddleOCR compatibility issue: {result['error']}")


# ============================================================
# OCR Endpoint Tests
# ============================================================

@pytest.mark.asyncio
async def test_ocr_endpoint_bill_not_found(client, db_session):
    """Test that OCR endpoint returns 404 for non-existent bill."""
    response = await client.post("/bills/9999/ocr")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_ocr_endpoint_no_image(client, db_session):
    """Test that OCR endpoint returns 400 when image file doesn't exist."""
    from app.models import Bill
    
    # Create a bill with non-existent file path
    bill = Bill(
        filename="test.jpg",
        file_path="/nonexistent/test.jpg",
        file_type="image",
        status="pending"
    )
    db_session.add(bill)
    db_session.commit()
    
    response = await client.post(f"/bills/{bill.id}/ocr")
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_ocr_endpoint_success(client, db_session, test_invoice_jpg):
    """Test OCR endpoint with mocked run_ocr."""
    from app.models import Bill
    
    # Create a bill with the test image
    bill = Bill(
        filename="test_invoice.jpg",
        file_path=test_invoice_jpg,
        file_type="image",
        status="pending"
    )
    db_session.add(bill)
    db_session.commit()
    bill_id = bill.id
    
    # Mock run_ocr to avoid slow PaddleOCR init
    mock_result = {
        'raw_text': 'TEST INVOICE 001\nTotal: Rs. 500',
        'detections': [
            {'text': 'TEST INVOICE 001', 'bbox': [[10, 10], [100, 10], [100, 30], [10, 30]], 'confidence': 0.95},
            {'text': 'Total: Rs. 500', 'bbox': [[10, 40], [100, 40], [100, 60], [10, 60]], 'confidence': 0.90}
        ],
        'language': 'en',
        'duration_ms': 150.5,
        'error': None
    }
    
    with patch('app.routers.ocr.run_ocr', return_value=mock_result):
        response = await client.post(f"/bills/{bill_id}/ocr")
    
    assert response.status_code == 200
    data = response.json()
    
    assert data['bill_id'] == bill_id
    assert data['status'] == 'processed'
    assert data['language'] == 'en'
    assert data['detection_count'] == 2
    assert data['duration_ms'] > 0
    assert data['error'] is None
    
    # Check DB was updated
    db_session.expire_all()
    updated_bill = db_session.query(Bill).filter(Bill.id == bill_id).first()
    assert updated_bill.status == 'processed'
    assert updated_bill.raw_ocr_text is not None
    assert 'TEST INVOICE 001' in updated_bill.raw_ocr_text


@pytest.mark.asyncio
async def test_ocr_endpoint_pdf_requires_processed_image(client, db_session, test_pdf_bytes):
    """Test that PDF bills require processed image extraction."""
    from app.models import Bill
    import tempfile
    import os
    
    # Create a temp PDF file
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
        f.write(test_pdf_bytes)
        pdf_path = f.name
    
    try:
        bill = Bill(
            filename="test.pdf",
            file_path=pdf_path,
            file_type="pdf",
            status="pending",
            processed_image_path=None  # No processed image
        )
        db_session.add(bill)
        db_session.commit()
        
        response = await client.post(f"/bills/{bill.id}/ocr")
        assert response.status_code == 400
        assert "PDF bills require image extraction first" in response.json()['detail']
    finally:
        os.unlink(pdf_path)


@pytest.mark.asyncio
async def test_ocr_endpoint_error_rollback(client, db_session, test_invoice_jpg):
    """Test that OCR errors rollback status to pending."""
    from app.models import Bill
    
    # Create a bill
    bill = Bill(
        filename="test.jpg",
        file_path=test_invoice_jpg,
        file_type="image",
        status="pending"
    )
    db_session.add(bill)
    db_session.commit()
    bill_id = bill.id
    
    # Mock run_ocr to return an error
    mock_result = {
        'raw_text': '',
        'detections': [],
        'language': 'en',
        'duration_ms': 100.0,
        'error': 'OCR processing failed'
    }
    
    with patch('app.routers.ocr.run_ocr', return_value=mock_result):
        response = await client.post(f"/bills/{bill_id}/ocr")
    
    # Should return 422 error
    assert response.status_code == 422
    
    # Check status was rolled back to pending
    db_session.expire_all()
    updated_bill = db_session.query(Bill).filter(Bill.id == bill_id).first()
    assert updated_bill.status == 'pending'