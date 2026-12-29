# Stage 0 — OCR Capability Test

## Purpose
Validate PaddleOCR on synthetic English, Hindi, and Marathi bills before building the full application.

## Setup
```powershell
cd c:\Users\asus\OneDrive\Desktop\inovice\evaluation
pip install -r requirements.txt
```

> **Windows note:** PaddlePaddle requires Visual C++ Redistributable 2015–2022. Download from https://aka.ms/vs/17/release/vc_redist.x64.exe if you see DLL errors.

> **Python version:** Tested on Python 3.10. PaddleOCR 2.7.3 does not support Python 3.12+.

## Run the test
```powershell
cd c:\Users\asus\OneDrive\Desktop\inovice\evaluation
python test_paddleocr.py
```

## What to look for
- `avg_confidence` per language: aim for > 0.80 on clean printed text
- `failed_bills`: any bill where OCR returned no text at all
- `low_confidence_bills`: bills where mean confidence < 0.60
- Devanagari detection: check whether Hindi/Marathi characters are read as blocks or gibberish

## Known limitations
- PaddlePaddle CPU-only on most laptops; expect 3–8 seconds per bill
- Handwritten text is NOT tested here (later stage)
- Synthetic fonts may differ from real scanned bills; real-world accuracy will vary

## Results
After running, see `results/ocr_test_results.json` for the full output.
