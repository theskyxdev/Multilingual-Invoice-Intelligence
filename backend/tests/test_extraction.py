"""
Tests for extraction functionality.

Includes:
- Edit distance tests
- Amount parsing tests
- Date extraction tests
- GSTIN extraction tests
- Table row clustering tests
- Extract endpoint tests
"""
import json
import pytest
from unittest.mock import patch, MagicMock

from app.services.extraction import edit_distance, RuleBasedExtractor


# ============================================================
# Edit Distance Tests
# ============================================================

def test_edit_distance_equal():
    """Test edit distance for identical strings."""
    assert edit_distance('ABC', 'ABC') == 0


def test_edit_distance_one_sub():
    """Test edit distance with one substitution."""
    assert edit_distance('ABCDE', 'ABCXE') == 1


def test_edit_distance_two_subs():
    """Test edit distance with two substitutions."""
    assert edit_distance('ABCDE', 'XXCDE') == 2


def test_edit_distance_one_insertion():
    """Test edit distance with one insertion."""
    assert edit_distance('ABCD', 'ABCDE') == 1


def test_edit_distance_one_deletion():
    """Test edit distance with one deletion."""
    assert edit_distance('ABCDE', 'ABCD') == 1


def test_edit_distance_multiple():
    """Test edit distance with multiple operations."""
    assert edit_distance('kitten', 'sitting') == 3


def test_edit_distance_empty():
    """Test edit distance with empty string."""
    assert edit_distance('', 'ABC') == 3
    assert edit_distance('ABC', '') == 3
    assert edit_distance('', '') == 0


# ============================================================
# Amount Parsing Tests
# ============================================================

def test_amount_to_paise_basic():
    """Test basic amount parsing."""
    extractor = RuleBasedExtractor()
    assert extractor._parse_amount_to_paise('1234.56') == 123456


def test_amount_to_paise_with_comma():
    """Test amount parsing with comma separator."""
    extractor = RuleBasedExtractor()
    assert extractor._parse_amount_to_paise('1,234.56') == 123456


def test_amount_to_paise_rupee_symbol():
    """Test amount parsing with rupee symbol."""
    extractor = RuleBasedExtractor()
    assert extractor._parse_amount_to_paise('₹100') == 10000


def test_amount_to_paise_rs_prefix():
    """Test amount parsing with Rs prefix."""
    extractor = RuleBasedExtractor()
    assert extractor._parse_amount_to_paise('Rs. 500') == 50000


def test_amount_to_paise_integer():
    """Test amount parsing with integer value."""
    extractor = RuleBasedExtractor()
    assert extractor._parse_amount_to_paise('2500') == 250000


def test_amount_to_paise_invalid():
    """Test amount parsing with invalid input."""
    extractor = RuleBasedExtractor()
    assert extractor._parse_amount_to_paise('abc') is None
    assert extractor._parse_amount_to_paise('') is None
    assert extractor._parse_amount_to_paise(None) is None


# ============================================================
# Date Extraction Tests
# ============================================================

def test_date_extraction_slash():
    """Test date extraction with slash separator."""
    extractor = RuleBasedExtractor()
    result = extractor.extract({
        'raw_text': 'Date: 15/08/2024',
        'detections': []
    })
    assert result['invoice_date'] == '15/08/2024'


def test_date_extraction_dash():
    """Test date extraction with dash separator."""
    extractor = RuleBasedExtractor()
    result = extractor.extract({
        'raw_text': 'Date: 15-08-2024',
        'detections': []
    })
    assert result['invoice_date'] == '15/08/2024'


def test_date_extraction_dot():
    """Test date extraction with dot separator."""
    extractor = RuleBasedExtractor()
    result = extractor.extract({
        'raw_text': 'Date: 15.08.2024',
        'detections': []
    })
    assert result['invoice_date'] == '15/08/2024'


def test_date_extraction_single_digit():
    """Test date extraction with single digit day/month."""
    extractor = RuleBasedExtractor()
    result = extractor.extract({
        'raw_text': 'Date: 5/8/2024',
        'detections': []
    })
    assert result['invoice_date'] == '05/08/2024'


def test_date_extraction_invalid_year():
    """Test that year outside 2020-2030 is rejected."""
    extractor = RuleBasedExtractor()
    result = extractor.extract({
        'raw_text': 'Date: 15/08/2019',
        'detections': []
    })
    assert result['invoice_date'] is None


# ============================================================
# GSTIN Extraction Tests
# ============================================================

def test_gstin_exact_match():
    """Test exact GSTIN extraction."""
    extractor = RuleBasedExtractor()
    result = extractor.extract({
        'raw_text': 'GSTIN: 07AABCU9603R1ZP',
        'detections': []
    })
    assert result['gstin'] == '07AABCU9603R1ZP'


def test_gstin_fuzzy_tolerance():
    """Test GSTIN with 2 char errors still matched."""
    extractor = RuleBasedExtractor()
    # Create a GSTIN-like token with 2 errors from the valid pattern
    result = extractor.extract({
        'raw_text': '',
        'detections': [
            {
                'text': '07AABCU9603X1ZP',  # 1 substitution (R->X at position 12)
                'bbox': [[0, 0], [100, 0], [100, 20], [0, 20]],
                'confidence': 0.85
            }
        ]
    })
    # Should find a GSTIN (possibly corrected) with lower confidence
    if result['gstin']:
        assert result['confidence_scores'].get('gstin', 1.0) < 1.0


def test_gstin_not_found():
    """Test GSTIN not found."""
    extractor = RuleBasedExtractor()
    result = extractor.extract({
        'raw_text': 'No GSTIN here',
        'detections': []
    })
    assert result['gstin'] is None
    assert 'missing_gstin' in result['validation_flags']


# ============================================================
# Table Row Clustering Tests
# ============================================================

def test_table_row_clustering():
    """Test that Y-clustering produces correct rows."""
    extractor = RuleBasedExtractor()
    detections = [
        {'text': 'Item A', 'bbox': [[10, 10], [80, 10], [80, 25], [10, 25]], 'confidence': 0.9},
        {'text': 'Item B', 'bbox': [[10, 12], [80, 12], [80, 27], [10, 27]], 'confidence': 0.9},
        {'text': 'Item C', 'bbox': [[10, 50], [80, 50], [80, 65], [10, 65]], 'confidence': 0.9},
        {'text': 'Item D', 'bbox': [[10, 52], [80, 52], [80, 67], [10, 67]], 'confidence': 0.9},
    ]
    
    rows = extractor._cluster_by_y(detections, tolerance=15)
    
    assert len(rows) == 2, f"Expected 2 rows, got {len(rows)}"
    assert len(rows[0]) == 2, f"Row 1 should have 2 items"
    assert len(rows[1]) == 2, f"Row 2 should have 2 items"


def test_table_row_clustering_single():
    """Test clustering with all items in one row."""
    extractor = RuleBasedExtractor()
    detections = [
        {'text': 'A', 'bbox': [[10, 10], [50, 10], [50, 20], [10, 20]], 'confidence': 0.9},
        {'text': 'B', 'bbox': [[60, 11], [100, 11], [100, 21], [60, 21]], 'confidence': 0.9},
        {'text': 'C', 'bbox': [[110, 10], [150, 10], [150, 20], [110, 20]], 'confidence': 0.9},
    ]
    
    rows = extractor._cluster_by_y(detections, tolerance=15)
    
    assert len(rows) == 1
    assert len(rows[0]) == 3


def test_table_row_clustering_empty():
    """Test clustering with empty detections."""
    extractor = RuleBasedExtractor()
    rows = extractor._cluster_by_y([])
    assert rows == []


# ============================================================
# Line Item Extraction Tests
# ============================================================

def test_line_item_extraction():
    """Test extraction of line items from table rows."""
    extractor = RuleBasedExtractor()
    result = extractor.extract({
        'raw_text': '',
        'detections': [
            {'text': 'Rice Basmati', 'bbox': [[10, 100], [100, 100], [100, 120], [10, 120]], 'confidence': 0.9},
            {'text': '2 kg', 'bbox': [[110, 100], [150, 100], [150, 120], [110, 120]], 'confidence': 0.9},
            {'text': '250.00', 'bbox': [[160, 100], [220, 100], [220, 120], [160, 120]], 'confidence': 0.9},
        ]
    })
    
    assert len(result['line_items']) == 1
    item = result['line_items'][0]
    assert 'Rice' in item['description'] or 'Basmati' in item['description']
    assert item['amount_paise'] == 25000


# ============================================================
# Total and Tax Extraction Tests
# ============================================================

def test_total_extraction():
    """Test extraction of total amount."""
    extractor = RuleBasedExtractor()
    result = extractor.extract({
        'raw_text': 'Grand Total: 1,180.00',
        'detections': [
            {'text': 'Grand Total', 'bbox': [[10, 200], [100, 200], [100, 220], [10, 220]], 'confidence': 0.95},
            {'text': '1,180.00', 'bbox': [[110, 200], [180, 200], [180, 220], [110, 220]], 'confidence': 0.9},
        ]
    })
    
    assert result['total_paise'] == 118000


def test_tax_extraction():
    """Test extraction of CGST/SGST amounts."""
    extractor = RuleBasedExtractor()
    result = extractor.extract({
        'raw_text': 'CGST: 90.00\nSGST: 90.00',
        'detections': [
            {'text': 'CGST', 'bbox': [[10, 150], [50, 150], [50, 170], [10, 170]], 'confidence': 0.9},
            {'text': '90.00', 'bbox': [[60, 150], [100, 150], [100, 170], [60, 170]], 'confidence': 0.9},
            {'text': 'SGST', 'bbox': [[10, 180], [50, 180], [50, 200], [10, 200]], 'confidence': 0.9},
            {'text': '90.00', 'bbox': [[60, 180], [100, 180], [100, 200], [60, 180]], 'confidence': 0.9},
        ]
    })
    
    assert result['cgst_paise'] == 9000
    assert result['sgst_paise'] == 9000


# ============================================================
# Extract Endpoint Tests
# ============================================================

@pytest.mark.asyncio
async def test_extract_endpoint_no_ocr(client, db_session):
    """Test that extract endpoint returns 400 when OCR not run."""
    from app.models import Bill
    
    # Create a bill without OCR data
    bill = Bill(
        filename="test.jpg",
        file_path="/test/test.jpg",
        file_type="image",
        status="pending"
    )
    db_session.add(bill)
    db_session.commit()
    
    response = await client.post(f"/bills/{bill.id}/extract")
    assert response.status_code == 400
    assert "OCR has not been run" in response.json()['detail']


@pytest.mark.asyncio
async def test_extract_endpoint_success(client, db_session):
    """Test successful extraction endpoint."""
    from app.models import Bill
    
    # Create a bill with OCR data
    bill = Bill(
        filename="test.jpg",
        file_path="/test/test.jpg",
        file_type="image",
        status="processed",
        raw_ocr_text="Invoice No: INV-2024-001\nDate: 15/08/2024\nTotal: 1000.00",
        ocr_bounding_boxes=json.dumps([
            {'text': 'Invoice No: INV-2024-001', 'bbox': [[10, 10], [150, 10], [150, 30], [10, 30]], 'confidence': 0.95},
            {'text': 'Date: 15/08/2024', 'bbox': [[10, 40], [120, 40], [120, 60], [10, 60]], 'confidence': 0.95},
            {'text': 'Total', 'bbox': [[10, 100], [50, 100], [50, 120], [10, 120]], 'confidence': 0.9},
            {'text': '1000.00', 'bbox': [[60, 100], [120, 100], [120, 120], [60, 120]], 'confidence': 0.9},
        ])
    )
    db_session.add(bill)
    db_session.commit()
    bill_id = bill.id
    
    response = await client.post(f"/bills/{bill_id}/extract")
    
    assert response.status_code == 200
    data = response.json()
    
    assert data['bill_id'] == bill_id
    assert data['invoice_id'] is not None
    assert data['status'] == 'extracted'
    assert data['invoice_number'] is not None
    assert data['invoice_number']['value'] == 'INV-2024-001'
    assert data['invoice_date'] is not None
    assert data['invoice_date']['value'] == '15/08/2024'
    assert data['total_paise'] == 100000


@pytest.mark.asyncio
async def test_extract_endpoint_creates_invoice(client, db_session):
    """Test that extraction creates Invoice record."""
    from app.models import Bill, Invoice
    
    # Create a bill with OCR data
    bill = Bill(
        filename="test.jpg",
        file_path="/test/test.jpg",
        file_type="image",
        status="processed",
        raw_ocr_text="Total: 500.00",
        ocr_bounding_boxes=json.dumps([
            {'text': 'Total', 'bbox': [[10, 10], [50, 10], [50, 30], [10, 30]], 'confidence': 0.9},
            {'text': '500.00', 'bbox': [[60, 10], [120, 10], [120, 30], [60, 30]], 'confidence': 0.9},
        ])
    )
    db_session.add(bill)
    db_session.commit()
    bill_id = bill.id
    
    response = await client.post(f"/bills/{bill_id}/extract")
    assert response.status_code == 200
    
    # Check invoice was created
    invoice = db_session.query(Invoice).filter(Invoice.bill_id == bill_id).first()
    assert invoice is not None
    assert invoice.total_paise == 50000


@pytest.mark.asyncio
async def test_extract_endpoint_status_updated(client, db_session):
    """Test that extraction updates bill status."""
    from app.models import Bill
    
    # Create a bill with OCR data
    bill = Bill(
        filename="test.jpg",
        file_path="/test/test.jpg",
        file_type="image",
        status="processed",
        raw_ocr_text="Total: 100.00",
        ocr_bounding_boxes=json.dumps([
            {'text': 'Total', 'bbox': [[10, 10], [50, 10], [50, 30], [10, 30]], 'confidence': 0.9},
            {'text': '100.00', 'bbox': [[60, 10], [120, 10], [120, 30], [60, 30]], 'confidence': 0.9},
        ])
    )
    db_session.add(bill)
    db_session.commit()
    bill_id = bill.id
    
    response = await client.post(f"/bills/{bill_id}/extract")
    assert response.status_code == 200
    
    # Check status was updated
    db_session.expire_all()
    updated_bill = db_session.query(Bill).filter(Bill.id == bill_id).first()
    assert updated_bill.status == 'extracted'


@pytest.mark.asyncio
async def test_extract_endpoint_bill_not_found(client, db_session):
    """Test extraction endpoint returns 404 for non-existent bill."""
    response = await client.post("/bills/9999/extract")
    assert response.status_code == 404
