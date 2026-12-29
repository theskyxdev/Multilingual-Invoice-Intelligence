# Stage 2 Implementation Plan: Upload & Image Processing

This plan implements the upload endpoint and image processing pipeline for the Invoice Intelligence app.

## Implementation Order

- [ ] 1. Update backend/app/models.py — add processed_image_path (nullable String) and processing_applied (nullable JSON string) columns to Bill model.
      Files: backend/app/models.py
      Verify: Database tables recreate on startup; new columns available.

- [ ] 2. Create backend/app/schemas.py additions — add processed_image_path and processing_applied to BillBase and BillResponse schemas.
      Files: backend/app/schemas.py
      Verify: Schema validation works with new fields.

- [ ] 3. Create backend/app/services/ directory and backend/app/services/__init__.py — create services package for image processing logic.
      Files: backend/app/services/__init__.py
      Verify: Package imports without errors.

- [ ] 4. Create backend/app/services/image_processing.py — implement image processing pipeline with load_image, deskew, crop_document, denoise, sharpen, and process_image functions.
      Files: backend/app/services/image_processing.py
      Verify: `python -c "from app.services.image_processing import process_image; print('OK')"` runs without errors.

- [ ] 5. Create backend/app/routers/upload.py — implement POST /bills/upload with file validation (JPEG/PNG/PDF only, 10MB max), UUID filename storage, duplicate detection (warn on same size+hash), and image processing for JPEG/PNG.
      Files: backend/app/routers/upload.py
      Verify: Router imports without errors.

- [ ] 6. Update backend/app/main.py — import and include the upload router.
      Files: backend/app/main.py
      Verify: `uvicorn backend.app.main:app --reload` starts without import errors.

- [ ] 7. Add GET /bills/{id}/preview and GET /bills/{id}/download to backend/app/routers/bills.py — preview returns processed image or original; download returns original file.
      Files: backend/app/routers/bills.py
      Verify: `pytest backend/tests/test_health.py` still passes.

- [ ] 8. Create backend/tests/conftest.py — add pytest fixture that generates a test invoice image programmatically using PIL (white 400×300 with black text 'TEST INVOICE 001').
      Files: backend/tests/conftest.py
      Verify: `python -c "from tests.conftest import test_invoice_image; print(test_invoice_image)"` works.

- [ ] 9. Create backend/tests/test_upload.py — test unsupported file type (400), oversized file (400), successful JPEG upload creates Bill, successful PNG triggers processing, PDF stores without processing, GET /bills/{id}/preview (200), GET /bills/{id}/download (200).
      Files: backend/tests/test_upload.py
      Verify: `pytest backend/tests/test_upload.py -v` — all tests pass.

- [ ] 10. Update backend/README.md — add Stage 2 section documenting /bills/upload endpoint, image processing steps, and test commands.
      Files: backend/README.md
      Verify: README displays correctly with new section.

## Key Design Decisions

- **Image processing functions** accept and return numpy arrays for testability and pipeline composition.
- **Duplicate detection** uses file size + SHA256 hash; warns but allows upload (non-blocking).
- **Timestamps** are UTC via datetime.utcnow() — SQLite stores them as timezone-naive.
- **Processed images** saved to backend/uploads/processed/ with UUID filenames; original to backend/uploads/.
- **No new dependencies** — opencv-python and Pillow already in requirements.txt.