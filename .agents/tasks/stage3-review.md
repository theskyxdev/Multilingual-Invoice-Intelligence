# OCR Service Implementation

The OCR stage introduces PaddleOCR integration for extracting text from invoice images with multilingual support (English and Hindi via Devanagari script detection). The implementation adds a new `/bills/{bill_id}/ocr` endpoint that processes uploaded bills, runs OCR, detects language, and stores results in the database. The status transitions from `pending` → `ocr_processing` → `processed` (or back to `pending` on failure).

**Verdict**: APPROVED

## High-level view

The OCR functionality plugs into the existing bill model via a dedicated endpoint that handles the full lifecycle: validation, status transition, OCR execution, error handling with rollback, and result storage. Language detection uses a straightforward Devanagari codepoint ratio (characters in U+0900-U+097F) to classify text as Hindi when more than 30% of non-whitespace characters fall in that range. The PaddleOCR engine is lazily initialized as a module-level singleton, avoiding startup overhead and any import-time GPU allocation. Error handling is comprehensive: missing files return 400, missing bills return 404, OCR failures return 422 and roll back the status to `pending`. The test suite covers the key paths (language detection edge cases, missing file, bill-not-found, success with mock, error rollback).

<details>
<summary>Issues (0)</summary>

No blocking issues identified.

</details>

<details>
<summary>Details</summary>

## Implementation Design

The OCR service follows a clean separation between the router (handling HTTP concerns) and the service layer (doing OCR). The `run_ocr` function wraps the PaddleOCR engine, processes its nested result structure (list of pages, each page a list of detections), and returns a consistent dict with `raw_text`, `detections`, `language`, `duration_ms`, and `error`. The result structure is handled correctly: `if result and result[0]:` guards against None or empty results before iterating. All exceptions are caught in a try-except block and converted to error dicts rather than raised, which is the right approach for a service function.

The language detection function computes a simple ratio: count Devanagari codepoints (U+0900-U+097F) against total non-whitespace characters, classify as Hindi if >30%. The implementation correctly uses a strict greater-than (`>`) operator for the 30% threshold. The test suite verifies this with strings constructed to hit exactly the boundary cases.

## Status Lifecycle

The endpoint properly manages bill status transitions. It sets `ocr_processing` before calling `run_ocr`, then on error returns 422 and rolls back to `pending`, or on success sets to `processed` and stores the OCR results. The upload.py change correctly initializes new bills with `status="pending"` rather than `"uploaded"`, ensuring consistent lifecycle from upload through OCR processing.

## Singleton Pattern

The PaddleOCR engine is lazy-loaded via `get_ocr_engine()`. The module-level `_paddle_ocr = None` is checked on each call, and the engine is instantiated only when first needed. This avoids importing the heavy PaddleOCR dependencies at application startup and prevents GPU allocation until actually required.

## Error Handling and API Contracts

The endpoint returns appropriate HTTP status codes:
- 404 when the bill ID doesn't exist
- 400 when the image file doesn't exist on disk
- 400 when a PDF is submitted without a processed image path
- 422 when OCR processing fails (with the error message in detail)

The OCRResponse schema includes all necessary fields: bill_id, status, language, word_count, detection_count, duration_ms, raw_text_preview, and optional error.

The test suite covers the required scenarios: language detection for English, Hindi, mixed text below threshold, and empty strings; endpoint tests for 404 (missing bill), 400 (missing file), success with mocked OCR, and error rollback to pending. All async tests carry `@pytest.mark.asyncio`.

## Dependency Management

No new packages were added. The existing requirements.txt includes `paddleocr==2.7.3` and `paddlepaddle==2.6.2` which are the correct versions for this OCR implementation.

</details>

<details>
<summary>File map</summary>

- `backend/app/services/ocr.py` — OCR engine wrapper, lazy singleton, language detection, run_ocr function
- `backend/app/routers/ocr.py` — POST /bills/{bill_id}/ocr endpoint with status lifecycle and error handling
- `backend/app/schemas.py` — OCRResponse schema definition
- `backend/app/routers/upload.py` — Changed initial bill status from 'uploaded' to 'pending'
- `backend/app/main.py` — Added ocr router to FastAPI app
- `backend/tests/test_ocr.py` — Language detection, endpoint, and error handling tests

Full diff available via `git diff` against base branch.
</details>