# Implementation Plan: Stage 4 — Field Extraction

This plan creates the extraction service that parses OCR results into structured invoice data.

---

## 1. Create extraction.py with edit_distance utility and BaseExtractor

**What**: Create the extraction service file with a native edit distance implementation (dynamic programming, no external deps) and abstract base class.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\app\services\extraction.py`

**Details**:
- `edit_distance(s1: str, s2: str) -> int`: Standard DP algorithm for Levenshtein distance
- `BaseExtractor` abstract class with `extract(ocr_result: dict) -> dict` abstract method
- OCR result dict has keys: `raw_text` (str), `detections` (list of {text, bbox, confidence})

**Verify**:
```bash
venv\Scripts\python.exe -c "from backend.app.services.extraction import edit_distance, BaseExtractor; print('OK')"
```

---

## 2. Implement amount_to_paise helper

**What**: Add utility function to parse amount strings like `'1,234.56'` or `'₹1,234'` into integer paise.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\app\services\extraction.py`

**Details**:
- Remove currency symbols (₹, Rs., $)
- Remove commas
- Parse as float, multiply by 100, round to int
- Handle None/empty gracefully (return None)
- Handle strings without decimal (e.g., `'1234'` -> 123400 paise)

**Verify**:
```bash
venv\Scripts\python.exe -c "from backend.app.services.extraction import amount_to_paise; assert amount_to_paise('1,234.56') == 123456; assert amount_to_paise('₹500') == 50000; print('OK')"
```

---

## 3. Implement RuleBasedExtractor.__init__ and shop_name extraction

**What**: Create RuleBasedExtractor class with OCR confidence threshold and implement shop name extraction from top-most bounding box.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\app\services\extraction.py`

**Details**:
- `__init__(self, ocr_confidence_threshold: float = 0.75)`
- Shop name logic:
  - Find detection with lowest Y coordinate (bbox[0][1] — first corner's Y)
  - Among detections in top 10% of Y range, pick longest text with confidence >= threshold
  - Return both value and `_original` (same since no transformation)
  - If no suitable detection, return None for both

**Verify**:
```bash
venv\Scripts\python.exe -c "
from backend.app.services.extraction import RuleBasedExtractor
ex = RuleBasedExtractor()
result = ex.extract({'raw_text': '', 'detections': [
    {'text': 'SHOP NAME ABC', 'bbox': [[10, 20], [100, 20], [100, 40], [10, 40]], 'confidence': 0.95},
    {'text': 'Item 1', 'bbox': [[10, 100], [80, 100], [80, 120], [10, 120]], 'confidence': 0.90}
]})
assert result['shop_name'] == 'SHOP NAME ABC', f'Got {result[\"shop_name\"]}'
print('OK')
"
```

---

## 4. Implement GSTIN extraction with fuzzy matching

**What**: Extract GSTIN using regex pattern and fuzzy search for near-matches (edit distance <= 2).

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\app\services\extraction.py`

**Details**:
- GSTIN regex: `[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}`
- Search raw_text with regex first
- If no match, iterate all detection texts and check edit_distance to valid GSTIN pattern:
  - Generate valid GSTIN prefix patterns and check distance
  - Or check each 15-char token against known GSTIN structure with tolerance 2
- For fuzzy matches, add `'low_gstin_confidence'` to validation_flags
- Store confidence from OCR detection where found

**Verify**:
```bash
venv\Scripts\python.exe -c "
from backend.app.services.extraction import RuleBasedExtractor
ex = RuleBasedExtractor()
# Exact match
result = ex.extract({'raw_text': 'GSTIN: 27AAPFU0939A1ZM', 'detections': []})
assert result['gstin'] == '27AAPFU0939A1ZM', f'Got {result[\"gstin\"]}'
# Fuzzy match (1 substitution)
result2 = ex.extract({'raw_text': '27AAPFU0939B1ZM', 'detections': [{'text': '27AAPFU0939B1ZM', 'bbox': [[0,0],[100,0],[100,20],[0,20]], 'confidence': 0.85}]})
assert result2['gstin'] is not None, 'Fuzzy GSTIN should be found'
print('OK')
"
```

---

## 5. Implement invoice_number and invoice_date extraction

**What**: Extract invoice number and date using regex patterns.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\app\services\extraction.py`

**Details**:
- Invoice number patterns (case-insensitive):
  - `INV[-/]\d{4}[-/]\d{3,}` (INV-2024-001, INV/2024/001)
  - `Bill\s*No[:.]?\s*\d+` (Bill No: 123)
  - `Invoice\s*No[:.]?\s*([A-Z0-9/-]+)`
- Date patterns:
  - `(\d{2})[/\-\.](\d{2})[/\-\.](\d{4})` with year 2020-2030
  - Normalize to DD/MM/YYYY format for storage
- Capture original text and confidence

**Verify**:
```bash
venv\Scripts\python.exe -c "
from backend.app.services.extraction import RuleBasedExtractor
ex = RuleBasedExtractor()
result = ex.extract({'raw_text': 'Invoice No: INV-2024-001\nDate: 15/08/2024', 'detections': []})
assert result['invoice_number'] == 'INV-2024-001', f'Got {result[\"invoice_number\"]}'
assert result['invoice_date'] == '15/08/2024', f'Got {result[\"invoice_date\"]}'
print('OK')
"
```

---

## 6. Implement line item table detection (Y-clustering)

**What**: Cluster OCR detections into table rows by Y-coordinate proximity (15px tolerance).

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\app\services\extraction.py`

**Details**:
- Extract Y from bbox[0][1] (first corner)
- Sort detections by Y
- Group into rows where Y difference <= 15px
- Return list of row groups, each containing detection dicts
- Handle None/empty detections gracefully

**Verify**:
```bash
venv\Scripts\python.exe -c "
from backend.app.services.extraction import RuleBasedExtractor
ex = RuleBasedExtractor()
rows = ex._cluster_by_y([
    {'text': 'Item A', 'bbox': [[10, 100], [80, 100], [80, 120], [10, 120]], 'confidence': 0.9},
    {'text': 'Rs. 100', 'bbox': [[100, 102], [180, 102], [180, 122], [100, 122]], 'confidence': 0.9},
    {'text': 'Item B', 'bbox': [[10, 150], [80, 150], [80, 170], [10, 170]], 'confidence': 0.9},
])
assert len(rows) == 2, f'Expected 2 rows, got {len(rows)}'
assert len(rows[0]) == 2, f'Row 1 should have 2 items'
print('OK')
"
```

---

## 7. Implement line item parsing (column detection within rows)

**What**: Within each Y-clustered row, detect columns by X-coordinate to extract description, quantity/unit, and amount.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\app\services\extraction.py`

**Details**:
- Sort detections in row by X (bbox[0][0])
- Leftmost = description (join if multiple text blocks)
- Middle = quantity/unit (parse numbers and units like kg, pcs, L)
- Rightmost = amount (parse with amount_to_paise)
- Build line_items list with keys: `description`, `description_original`, `quantity`, `quantity_original`, `unit`, `unit_original`, `rate_paise`, `rate_paise_original`, `amount_paise`, `amount_paise_original`, `bbox` (JSON), `confidence`
- Skip rows that don't look like line items (e.g., headers, totals)

**Verify**:
```bash
venv\Scripts\python.exe -c "
from backend.app.services.extraction import RuleBasedExtractor
ex = RuleBasedExtractor()
result = ex.extract({'raw_text': '', 'detections': [
    {'text': 'Rice Basmati', 'bbox': [[10, 100], [80, 100], [80, 120], [10, 120]], 'confidence': 0.9},
    {'text': '2 kg', 'bbox': [[90, 100], [130, 100], [130, 120], [90, 120]], 'confidence': 0.9},
    {'text': '250.00', 'bbox': [[140, 100], [200, 100], [200, 120], [140, 120]], 'confidence': 0.9},
]})
assert len(result['line_items']) == 1, f'Got {len(result[\"line_items\"])} items'
item = result['line_items'][0]
assert item['description'] == 'Rice Basmati'
assert item['amount_paise'] == 25000
print('OK')
"
```

---

## 8. Implement tax and total extraction

**What**: Extract subtotal, CGST, SGST, IGST, and total amounts using keyword proximity search.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\app\services\extraction.py`

**Details**:
- Keyword patterns (case-insensitive, with optional whitespace):
  - Subtotal: `Sub\s*Total`, `Subtotal`
  - CGST: `CGST`, `C.G.S.T`
  - SGST: `SGST`, `S.G.S.T`
  - IGST: `IGST`, `I.G.S.T`
  - Total: `Grand\s*Total`, `Total\s*Amount`, `Amount\s*Payable`, `Total` (but not Sub Total)
- For each keyword, search for nearby amount in same line or next detection
- Use amount_to_paise for parsing
- Store both value and _original

**Verify**:
```bash
venv\Scripts\python.exe -c "
from backend.app.services.extraction import RuleBasedExtractor
ex = RuleBasedExtractor()
result = ex.extract({'raw_text': 'Sub Total: 1,000.00\nCGST: 90.00\nSGST: 90.00\nGrand Total: 1,180.00', 'detections': []})
assert result['subtotal_paise'] == 100000, f'Got {result[\"subtotal_paise\"]}'
assert result['cgst_paise'] == 9000
assert result['sgst_paise'] == 9000
assert result['total_paise'] == 118000
print('OK')
"
```

---

## 9. Implement full extract() method with confidence scoring

**What**: Complete the extract() method that orchestrates all extraction and builds confidence_scores dict and validation_flags list.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\app\services\extraction.py`

**Details**:
- Call all extraction methods
- Build result dict with all 17 field pairs (value + _original)
- confidence_scores: dict mapping field name to confidence (0.0-1.0)
  - Use OCR detection confidence where available
  - For regex extractions, use 0.85 as default
  - For fuzzy matches, use lower confidence based on edit distance
- validation_flags: list of strings for issues:
  - `'low_confidence_{field_name}'` for any field with confidence < threshold
  - `'missing_gstin'` if GSTIN not found
  - `'missing_total'` if total not found
  - `'tax_mismatch'` if total != subtotal + taxes (within 1% tolerance)
- Handle None/empty OCR input gracefully

**Verify**:
```bash
venv\Scripts\python.exe -c "
from backend.app.services.extraction import RuleBasedExtractor
ex = RuleBasedExtractor()
result = ex.extract({'raw_text': '', 'detections': []})
assert 'confidence_scores' in result
assert 'validation_flags' in result
assert isinstance(result['line_items'], list)
print('OK')
"
```

---

## 10. Add ExtractionResponse schema

**What**: Add Pydantic schema for extraction endpoint response.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\app\schemas.py`

**Details**:
```python
class ExtractionResponse(BaseModel):
    bill_id: int
    invoice_id: Optional[int] = None
    status: str  # 'extracted' or 'failed'
    fields: dict  # All extracted field values
    low_confidence_fields: List[str]  # Fields below threshold
    validation_flags: List[str]
    error: Optional[str] = None
```

**Verify**:
```bash
venv\Scripts\python.exe -c "from backend.app.schemas import ExtractionResponse; print('OK')"
```

---

## 11. Create invoice_service.py with create_invoice_from_extraction

**What**: Create service for persisting Invoice and LineItem records from extraction result.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\app\services\invoice_service.py`

**Details**:
- `create_invoice_from_extraction(bill_id: int, extraction_result: dict, db: Session) -> Invoice`
- Create Invoice record with all fields from extraction_result
- For each item in extraction_result['line_items'], create LineItem record
- Store confidence_scores as JSON string
- Store validation_flags as JSON string
- Set invoice_number_original, gstin_original, etc. from extraction_result
- Return the created Invoice

**Verify**:
```bash
venv\Scripts\python.exe -c "from backend.app.services.invoice_service import create_invoice_from_extraction; print('OK')"
```

---

## 12. Add POST /bills/{id}/extract endpoint to bills router

**What**: Add extraction endpoint that runs extraction on OCR'd bill and creates invoice.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\app\routers\bills.py`

**Details**:
- Import RuleBasedExtractor and create_invoice_from_extraction
- Endpoint: `POST /bills/{bill_id}/extract`
- Validation:
  - Bill must exist (404)
  - Bill must have raw_ocr_text or ocr_bounding_boxes (400 if OCR not run)
- Parse ocr_bounding_boxes JSON to detections list
- Call `RuleBasedExtractor().extract({'raw_text': bill.raw_ocr_text, 'detections': detections})`
- Call `create_invoice_from_extraction(bill.id, result, db)`
- Update `bill.status = 'extracted'`
- Return ExtractionResponse with all fields
- On exception, return 422 with error message

**Verify**:
```bash
venv\Scripts\python.exe -c "
# Quick import check
from backend.app.routers.bills import router
routes = [r.path for r in router.routes]
assert '{bill_id}/extract' in routes, f'Routes: {routes}'
print('OK')
"
```

---

## 13. Write unit tests for edit_distance

**What**: Add tests for the native edit distance implementation.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\tests\test_extraction.py`

**Details**:
- `test_edit_distance_identical`: distance('ABCDE', 'ABCDE') == 0
- `test_edit_distance_one_substitution`: distance('ABCDE', 'ABCXE') == 1
- `test_edit_distance_one_insertion`: distance('ABCD', 'ABCDE') == 1
- `test_edit_distance_one_deletion`: distance('ABCDE', 'ABCD') == 1
- `test_edit_distance_multiple`: distance('kitten', 'sitting') == 3
- `test_edit_distance_empty`: distance('', 'ABC') == 3

**Verify**:
```bash
venv\Scripts\python.exe -m pytest backend\tests\test_extraction.py::TestEditDistance -v
```

---

## 14. Write unit tests for GSTIN fuzzy matching

**What**: Add tests for GSTIN extraction with exact and fuzzy matches.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\tests\test_extraction.py`

**Details**:
- `test_gstin_exact_match`: Valid GSTIN found in text
- `test_gstin_fuzzy_1_error`: GSTIN with 1 char substitution found
- `test_gstin_fuzzy_2_errors`: GSTIN with 2 char substitutions found
- `test_gstin_not_found`: Returns None for no GSTIN
- `test_gstin_with_confidence`: Confidence score recorded from OCR detection

**Verify**:
```bash
venv\Scripts\python.exe -m pytest backend\tests\test_extraction.py::TestGSTINExtraction -v
```

---

## 15. Write unit tests for date and amount parsing

**What**: Add tests for date format handling and amount-to-paise conversion.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\tests\test_extraction.py`

**Details**:
- `test_date_slash_format`: '15/08/2024' parsed correctly
- `test_date_dash_format`: '15-08-2024' parsed correctly
- `test_date_dot_format`: '15.08.2024' parsed correctly
- `test_date_invalid_year`: Returns None for year outside 2020-2030
- `test_amount_simple`: '1234' -> 123400 paise
- `test_amount_with_decimal`: '1,234.56' -> 123456 paise
- `test_amount_with_currency`: '₹1,234' -> 123400 paise
- `test_amount_empty`: None/empty returns None

**Verify**:
```bash
venv\Scripts\python.exe -m pytest backend\tests\test_extraction.py::TestDateParsing -v
venv\Scripts\python.exe -m pytest backend\tests\test_extraction.py::TestAmountParsing -v
```

---

## 16. Write unit tests for table row clustering

**What**: Add tests for Y-coordinate clustering algorithm.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\tests\test_extraction.py`

**Details**:
- `test_cluster_single_row`: All detections in one Y range form one row
- `test_cluster_multiple_rows`: Detections with different Y values form separate rows
- `test_cluster_tolerance`: Detections within 15px Y difference are same row
- `test_cluster_empty`: Empty detections return empty list

**Verify**:
```bash
venv\Scripts\python.exe -m pytest backend\tests\test_extraction.py::TestRowClustering -v
```

---

## 17. Write integration tests for extract endpoint

**What**: Add endpoint tests for extraction flow.

**Files**:
- `c:\Users\asus\OneDrive\Desktop\inovice\backend\tests\test_extraction.py`

**Details**:
- `test_extract_before_ocr`: POST /bills/{id}/extract without OCR returns 400
- `test_extract_success`: POST /bills/{id}/extract after OCR returns 200 with invoice_id
- `test_extract_creates_invoice`: Invoice record created in database
- `test_extract_creates_line_items`: LineItem records created
- `test_extract_status_updated`: Bill status set to 'extracted'

**Verify**:
```bash
venv\Scripts\python.exe -m pytest backend\tests\test_extraction.py::TestExtractEndpoint -v
```

---

## 18. Run full test suite and verify extraction flow

**What**: Run all tests to ensure no regressions and extraction works end-to-end.

**Files**:
- All test files

**Details**:
- Run pytest on all extraction tests
- Run pytest on existing tests to ensure no regressions
- Verify import chain works

**Verify**:
```bash
venv\Scripts\python.exe -m pytest backend\tests\ -v --tb=short
```

Expected: All tests pass, no regressions in existing functionality.

---

## Summary

| Step | File | Purpose |
|------|------|---------|
| 1 | extraction.py | BaseExtractor + edit_distance |
| 2 | extraction.py | amount_to_paise helper |
| 3 | extraction.py | Shop name extraction |
| 4 | extraction.py | GSTIN + fuzzy matching |
| 5 | extraction.py | Invoice number + date |
| 6 | extraction.py | Y-clustering for tables |
| 7 | extraction.py | Line item parsing |
| 8 | extraction.py | Tax + total extraction |
| 9 | extraction.py | Full extract() method |
| 10 | schemas.py | ExtractionResponse schema |
| 11 | invoice_service.py | Invoice persistence |
| 12 | bills.py | POST /extract endpoint |
| 13-17 | test_extraction.py | Unit + integration tests |
| 18 | all | Full test suite |
