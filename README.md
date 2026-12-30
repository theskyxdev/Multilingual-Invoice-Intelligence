# 📄 Multilingual Invoice Intelligence

> An intelligent web application for Indian small shop owners to digitize bills, extract fields automatically, and generate GST-ready summaries.

**Live Features:** Upload invoices → OCR text extraction → Automatic field parsing → Review & correct → Monthly summaries with tax calculations

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61dafb.svg)](https://reactjs.org/)
[![Tests](https://img.shields.io/badge/tests-60%2F60%20passing-brightgreen.svg)](#testing)

---

## 🎯 Features

✅ **Multi-format Upload** — JPEG, PNG, PDF support (max 10MB)  
✅ **Multilingual OCR** — English, हिंदी, मराठी via PaddleOCR  
✅ **Smart Extraction** — Shop name, GSTIN, invoice number, date, line items, taxes  
✅ **Fuzzy GSTIN Matching** — Tolerates OCR errors (edit distance ≤ 2)  
✅ **Image Preprocessing** — Auto-rotation, cropping, denoising, sharpening  
✅ **Inline Corrections** — Click any field to edit, saves to database with audit trail  
✅ **Monthly Summaries** — KPI cards, grouped tables, search/filter, CSV export  
✅ **Responsive UI** — Mobile-first design with Tailwind CSS  

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Browser (React 18 + Tailwind CSS + Vite)                  │
│  ├─ Upload Page (drag-drop, 3-step progress)               │
│  ├─ Bills List (search, status badges)                     │
│  ├─ Bill Detail (image + extracted fields, inline edit)    │
│  └─ Summary (monthly KPIs, CSV export)                     │
└───────────────────┬─────────────────────────────────────────┘
                    │ REST API (JSON)
┌───────────────────▼─────────────────────────────────────────┐
│  FastAPI Backend (Python 3.11)                              │
│  ├─ Routers: /health, /bills, /upload, /ocr                │
│  ├─ Services:                                               │
│  │  ├─ Image Processing (OpenCV: deskew, crop, denoise)    │
│  │  ├─ OCR Service (PaddleOCR singleton, multilingual)     │
│  │  ├─ Extraction (rule-based + fuzzy matching)            │
│  │  └─ Invoice Service (create invoices + line items)      │
│  └─ Database (SQLAlchemy ORM)                               │
└───────────────────┬─────────────────────────────────────────┘
                    │
┌───────────────────▼─────────────────────────────────────────┐
│  SQLite Database                                             │
│  ├─ bills (file metadata, OCR text, status)                │
│  ├─ invoices (extracted fields, paise integers)            │
│  ├─ line_items (qty, rate, amount per row)                 │
│  └─ corrections (audit trail: original → corrected)        │
└─────────────────────────────────────────────────────────────┘
```

---
<img width="1902" height="1015" alt="Screenshot 2026-12-30 111039" src="https://github.com/user-attachments/assets/a2cdc500-bce2-4f22-832e-1a5adc15e138" />

<img width="1516" height="1038" alt="Screenshot 2026-12-30 111115" src="https://github.com/user-attachments/assets/c95395df-70d6-49b9-9907-6fb7b96e9fbd" />



## 🚀 Quick Start

### Prerequisites

- **Python 3.11** (required for PaddleOCR compatibility)
- **Node.js 18+** (for frontend)
- **Git**

### 1. Clone Repository

```bash
git clone https://github.com/theskyxdev/Multilingual-Invoice-Intelligence.git
cd Multilingual-Invoice-Intelligence
```

### 2. Backend Setup

```bash
# Create virtual environment (Python 3.11)
py -3.11 -m venv venv

# Activate (Windows)
.\venv\Scripts\Activate.ps1

# Activate (Mac/Linux)
source venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt
```

### 3. Frontend Setup

```bash
cd frontend
npm install
```

### 4. Run the Application

**Terminal 1 — Backend:**
```bash
# From project root with venv activated
uvicorn backend.app.main:app --port 8000 --reload
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
```

### 5. Access

- **Frontend:** http://localhost:5173
- **API Docs (Swagger):** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/health

---

## 📚 Usage

### Upload & Process an Invoice

1. Navigate to **Upload** page (http://localhost:5173/upload)
2. **Drag & drop** an invoice image or click to select
3. Watch the **3-step progress**:
   - ✅ Upload (file validation)
   - ✅ OCR (text extraction with PaddleOCR)
   - ✅ Extract (field parsing with fuzzy matching)
4. Click **"View Details"** to see results

### Review & Correct

1. See **original image** side-by-side with **extracted fields**
2. **Click any field** to edit (shop name, GSTIN, amounts, etc.)
3. Changes are **saved automatically** to the database
4. All corrections are logged in the `corrections` table with timestamps

### View Monthly Summary

1. Navigate to **Summary** page
2. See **KPI cards**: Total bills, Total amount, Total CGST/SGST, Avg bill value
3. Browse **grouped table** by month
4. **Click any month row** to filter the bills table below
5. Use **search** to find specific shops or invoice numbers
6. Click **"Download CSV"** to export all data

---

## 🧪 Testing

**60 tests, all passing:**

```bash
cd backend
pytest tests/ -v
```

**Test coverage:**
- ✅ Health endpoint (5 tests)
- ✅ Upload & validation (6 tests)
- ✅ OCR & language detection (10 tests)
- ✅ Field extraction (32 tests: fuzzy GSTIN, dates, amounts, line items, taxes)
- ✅ Invoice service (7 tests)

---

## 🛠️ Tech Stack

### Backend
- **FastAPI 0.115** — Modern async web framework
- **SQLAlchemy 2.0** — ORM for database models
- **SQLite** — Embedded database (zero config)
- **PaddleOCR 2.7.3** — Multilingual OCR engine
- **OpenCV 4.10** — Image preprocessing
- **pytest** — Unit and integration testing

### Frontend
- **React 18** — UI library
- **Vite 6** — Build tool (fast HMR)
- **Tailwind CSS 3** — Utility-first CSS
- **Axios** — HTTP client
- **React Router 7** — Client-side routing

---

## 📄 License

This project is built for educational purposes as part of a final-year engineering project.

---

## 👨‍💻 Author

**theskyxdev**  
GitHub: [@theskyxdev](https://github.com/theskyxdev)

---

**⭐ If this project helped you, please give it a star on GitHub!**
