Multilingual Invoice Intelligence for Small Shops
=================================================

A web app for Indian shop owners to upload bills and get GST-ready summaries.
Supports English, Hindi and Marathi via PaddleOCR.

ARCHITECTURE

  Browser (React + Tailwind)
       │  REST API (JSON)
       ▼
  FastAPI (Python 3.11)
  ├── OCR Layer    — PaddleOCR (en/hi/mr)
  ├── Extract Layer — rules + bbox positions
  ├── Validate Layer — GSTIN, tax sums
  └── Storage Layer — SQLite (paise integers)

TECH STACK
  Backend : Python 3.11, FastAPI, SQLAlchemy, SQLite, PaddleOCR, OpenCV
  Frontend: React, Tailwind CSS (Stage 5)
  Tests   : pytest, httpx

REQUIREMENTS
  Python 3.11 (required — PaddleOCR is pinned to this version)

SETUP
  py -3.11 -m venv venv
  venv\Scripts\activate   # Windows
  pip install -r backend/requirements.txt
  copy backend\.env.example backend\.env

RUN
  uvicorn backend.app.main:app --reload
  Open http://localhost:8000/docs

PROJECT STAGES
  0. OCR Evaluation  — compare PaddleOCR / Tesseract / EasyOCR  ✓
  1. Foundation      — FastAPI, DB models, health endpoint        ← you are here
  2. Upload          — file upload, validation, storage
  3. OCR             — PaddleOCR integration, bbox extraction
  4. Extraction      — field parsing, table detection
  5. Validation      — GSTIN checks, tax sums, duplicate detection
  6. Correction UI   — React side-by-side editor
  7. Summary         — monthly reports, search, filters
  8. Export          — Excel and CSV download
  9. Evaluation      — CER / field accuracy benchmark
  10. Polish         — mobile UI, i18n (en/hi/mr), error states

NOTES
  All monetary values stored as INTEGER paise (₹1 = 100 paise).
  Every OCR-extracted field stores both original and corrected value.