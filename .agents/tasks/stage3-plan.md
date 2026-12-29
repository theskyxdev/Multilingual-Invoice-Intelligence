# Stage 3 Implementation Plan: OCR with PaddleOCR

This plan implements OCR capabilities for the Invoice Intelligence app using PaddleOCR.

## Implementation Order

- [ ] 1. Fix upload.py status field — change `status="uploaded"` to `status="pending"` in backend/app/routers/upload.py (line ~137).
      Files: backend/app/routers/upload.py
      Verify: Existing tests still pass.

- [ ] 2. Create backend/app/services/ocr.py — PaddleOCR service with:
      - Module-level `_ocr_instance: Optional[PaddleOCR] = None` singleton
      - `get_ocr() -> PaddleOCR` — lazy initialization, thread-safe
      - `detect_language(text: str) -> str` — returns 'hi' if >30% of non-whitespace chars in Devanagari range (U+0900–U+097F), else 'en'
      - `run_ocr(image_path: str, languages=['en', 'hi']) -> dict` — returns {raw_text (str), detections (list of {text, bbox, confidence}), language (str), duration_ms (float)}. Uses processed image if exists, falls back to original. Wraps errors in {error: str} dict.
      Files: backend/app/services/ocr.py
      Verify: `python -c "from app.services.ocr import get_ocr; print('OK')"` runs without import errors.

- [ ] 3. Add OCRResponse schema to backend/app/schemas.py — include bill_id, status, language, word_count, detection_count, duration_ms, raw_text_preview, error (optional).
      Files: backend/app/schemas.py
      Verify: Schema validation works.

- [ ] 4. Add POST /bills/{id}/ocr endpoint to backend/app/routers/bills.py:
      - Gets bill, verifies exists (404)
      - Verifies image file exists on disk (400)
      - Sets bill.status = 'ocr_processing' and commits
      - Calls run_ocr on processed_image_path (fallback to file_path)
      - On success: sets status='processed', raw_ocr_text, ocr_bounding_boxes (JSON string), ocr_language
      - Returns OCRResponse with summary (202 Accepted)
      - On OCR failure: sets status='failed', returns 422 with error message
      Files: backend/app/routers/bills.py
      Verify: Router imports without errors.

- [ ] 5. Update BillUpdate schema in backend/app/schemas.py — add 'ocr_processing' and 'failed' to allowed status values.
      Files: backend/app/schemas.py
      Verify: Schema validation works.

- [ ] 6. Create backend/tests/test_ocr.py — test cases:
      - test_ocr_service_language_detection_english: call detect_language('HELLO WORLD') returns 'en'
      - test_ocr_service_language_detection_hindi: call detect_language with Devanagari text returns 'hi'
      - test_ocr_service_error_handling: run_ocr with missing file returns error dict
      - test_ocr_endpoint_success: POST /bills/{id}/ocr with test image returns 202, updates bill status to 'processed'
      - test_ocr_endpoint_bill_not_found: POST /bills/9999/ocr returns 404
      - test_ocr_endpoint_no_image: POST /bills/{id}/ocr when file missing returns 400
      - Mock PaddleOCR if needed to keep tests fast (PaddleOCR init takes 10–30s)
      Files: backend/tests/test_ocr.py
      Verify: `cd c:\Users\asus\OneDrive\Desktop\inovice\backend && c:\Users\asus\OneDrive\Desktop\inovice\venv\Scripts\python.exe -m pytest tests/test_ocr.py -v` — all tests pass.

- [ ] 7. Run full test suite to verify integration:
      - `cd c:\Users\asus\OneDrive\Desktop\inovice\backend && c:\Users\asus\OneDrive\Desktop\inovice\venv\Scripts\python.exe -m pytest tests/ -v`
      Files: All modified files
      Verify: All tests pass.

## Key Design Decisions

- **Lazy singleton for PaddleOCR** — avoids 10-30s initialization on every import, reuses across requests.
- **Language detection logic** — counts non-whitespace characters; if >30% are in Devanagari Unicode block (U+0900–U+097F), returns 'hi', otherwise 'en'.
- **Bounding box format** — stored as JSON string: [{"text": str, "bbox": [[x1,y1],[x2,y2],[x3,y3],[x4,y4]], "confidence": float}, ...]
- **Processed image fallback** — uses processed_image_path if exists, otherwise falls back to file_path.
- **Status workflow**: pending → ocr_processing → processed (or failed) → reviewed
- **Sync with BackgroundTasks option** — for simplicity, returns 202 Accepted synchronously; can add BackgroundTasks later if needed.
- **No new packages** — paddleocr and paddlepaddle already in requirements.txt.