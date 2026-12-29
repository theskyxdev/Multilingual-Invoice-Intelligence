# Stage 0 — PaddleOCR Capability Test Results

> **All numbers in this report are taken directly from `ocr_test_results.json`. Nothing is invented.**

---

## 1. Environment

| Item | Value |
|------|-------|
| Test date | 2026-12-30 |
| Python version | 3.11.9 |
| paddlepaddle | 2.6.2 |
| paddleocr | 2.7.3 |
| numpy | 1.26.4 |
| opencv-python | 4.6.0.66 |
| Pillow | 13.0.0 |
| Hardware | CPU only (use_gpu=False) |

**Note on version changes:** The original `requirements.txt` pinned `paddlepaddle==2.6.0`, which was removed from PyPI. Version 2.6.2 (a patch bump) was used instead. `opencv-python` was downgraded from 4.9.0.80 to 4.6.0.66 because PaddleOCR 2.7.3 requires `<=4.6.0.66`. `numpy` was resolved to 1.26.4 (satisfying `>=1.24.4,<2.0`) because OpenCV 4.6.x was compiled against the numpy 1.x ABI.

---

## 2. Per-Bill Results

| Filename | Language | Success | Time (s) | Avg Conf | Lines | GSTIN | Inv No | Date | Total |
|----------|----------|---------|----------|----------|-------|-------|--------|------|-------|
| sample_en_001.jpg | English | Y | 1.525 | 0.973 | 24 | Y | Y | Y | Y |
| sample_en_002.jpg | English | Y | 1.064 | 0.978 | 23 | Y | Y | Y | Y |
| sample_en_003.jpg | English | Y | 1.009 | 0.980 | 24 | Y | Y | Y | Y |
| sample_en_004.jpg | English | Y | 1.025 | 0.976 | 23 | Y | Y | Y | Y |
| sample_en_005.jpg | English | Y | 1.015 | 0.977 | 24 | Y | Y | Y | Y |
| sample_hi_001.jpg | Hindi | Y | 1.856 | 0.770 | 36 | N | Y | N | Y |
| sample_hi_002.jpg | Hindi | Y | 1.794 | 0.773 | 33 | N | Y | N | Y |
| sample_hi_003.jpg | Hindi | Y | 1.668 | 0.786 | 35 | N | N | N | Y |
| sample_hi_004.jpg | Hindi | Y | 1.742 | 0.777 | 37 | N | N | N | Y |
| sample_hi_005.jpg | Hindi | Y | 1.786 | 0.804 | 33 | N | N | N | Y |
| sample_mr_001.jpg | Marathi | Y | 2.004 | 0.799 | 35 | N | N | N | Y |
| sample_mr_002.jpg | Marathi | Y | 1.644 | 0.766 | 29 | N | N | N | Y |
| sample_mr_003.jpg | Marathi | Y | 1.740 | 0.777 | 36 | N | N | N | Y |
| sample_mr_004.jpg | Marathi | Y | 1.755 | 0.764 | 32 | N | N | N | Y |
| sample_mr_005.jpg | Marathi | Y | 1.706 | 0.811 | 31 | N | Y | N | Y |

---

## 3. Language Summary

| Language | Bills Tested | Successful | Success Rate | Avg Confidence | Avg Time (s) |
|----------|-------------|------------|--------------|----------------|--------------|
| English | 5 | 5 | 100% | 0.977 | 1.13 |
| Hindi | 5 | 5 | 100% | 0.782 | 1.77 |
| Marathi | 5 | 5 | 100% | 0.783 | 1.77 |
| **Total** | **15** | **15** | **100%** | — | — |

---

## 4. Field Detection Rates

| Field | Detected | Total Successful | Rate |
|-------|----------|-----------------|------|
| GSTIN | 5 | 15 | 33.3% |
| Invoice Number | 8 | 15 | 53.3% |
| Date | 5 | 15 | 33.3% |
| Total | 15 | 15 | 100.0% |

**Explanation of low GSTIN/Date rates:** English bills detected all 4 fields correctly (5/5 each). Hindi and Marathi bills scored 0/5 for GSTIN and date because the Devanagari-script headers corrupted the surrounding Latin text. For example, `GSTIN:` was read as `GSTIIN` and `27AABCU9603R1ZM` as `27AAEUGEO3H1ZM` — close but breaking the regex pattern. Similarly, the date `15/03/2024` was read as `15/032021`, which also breaks the date regex. `Total` was detected in all 15 bills because the word "TOTAL" is printed in uppercase Latin on every bill including Hindi/Marathi ones.

---

## 5. Sample OCR Output

### 5a. English — sample_en_001.jpg (avg confidence: 0.973)

```
1: Green Mart
2: GSTIN:27AABCU9603R1ZM
3: Invoice: INV-2024-001
4: Date: 15/03/2024
5: 123 Market Street Pune - 411001
6: Phone:00000-00000
7: Description
8: Qty Unit Rate
9: Amount
10: Rice (Basmati)
11: 10.0 kgRs.45.00 Rs.450.00
12: Wheat Flour
```

**Observation:** English text is read cleanly. GSTIN, invoice number, and date are all correct. The table header is split across two OCR lines ("Description" / "Qty Unit Rate / Amount") because the font size makes the columns group differently than expected — a known issue with the default Pillow bitmap font.

### 5b. Hindi — sample_hi_001.jpg (avg confidence: 0.770)

```
1: GSTIIN
2: 27AAEUGEO3H1ZM
3: Inwice.
4: INV-2021-00E
5: Dte
6: 15/032021
7: 123 Market Slreet Pune
8: 411(
9: Phone.
10: OoOOO-0OOOO
11: Deseriptio
12: गly
```

**Observation:** Devanagari text in the shop name section scrambles the adjacent Latin text. `GSTIN:` becomes `GSTIIN`, the GSTIN value has substitution errors (`U→E`, `9603→GEO3`, `Z→Z`), and the invoice number has garbled digits. Line 12 shows a partial Devanagari character mixed with a Latin "ly" — this is the OCR misreading the Devanagari script label for "Qty".

### 5c. Marathi — sample_mr_001.jpg (avg confidence: 0.799)

```
1: ESTIN
2: 27AAEUGEO3H1ZM
3: Inwoice.
4: INV-20201
5: Dte
6: 15/32021
7: 123 Market Street Pune
8: 4110१
9: Phone.
10: OoOOO-0OOOO
11: Deseription
12: Dly
```

**Observation:** Marathi shows similar degradation to Hindi on Latin fields. Notably, line 8 mixes a Latin numeral with a Devanagari `१` — the model correctly identifies the Devanagari digit but reads the postal code incorrectly. Street address text is read correctly on line 7.

---

## 6. Low-Confidence Lines (confidence < 0.60)

All English bills had zero low-confidence lines. The following were flagged across Hindi and Marathi bills:

| Filename | Confidence | OCR Text | Root Cause |
|----------|------------|----------|------------|
| sample_hi_001.jpg | 0.570 | `411(` | Postal code partially obscured by Devanagari layout |
| sample_hi_001.jpg | 0.542 | `गly` | Devanagari + Latin character collision |
| sample_hi_001.jpg | 0.511 | `1.0ठ` | Devanagari ठ substituted into numeric field |
| sample_hi_001.jpg | 0.535 | `णA` | Devanagari fragment at end of line |
| sample_hi_002.jpg | 0.591 | `4110(` | Postal code |
| sample_hi_002.jpg | 0.592 | `Ik 1G.BO` | Mixed script in amount column |
| sample_hi_002.jpg | 0.539 | `णाAा` | Devanagari matras mixed with Latin A |
| sample_hi_003.jpg | 0.509 | `खndge` | Devanagari ख merged with "ndge" (from "Bandage") |
| sample_hi_003.jpg | 0.539 | `F 85.O` | Amount field with zero rendered as O |
| sample_hi_003.jpg | 0.539 | `णA` | Devanagari fragment |
| sample_hi_004.jpg | 0.587 | `4110(` | Postal code |
| sample_hi_004.jpg | 0.564 | `-` | Separator line fragment |
| sample_hi_004.jpg | 0.579 | `180.O0` | Amount: zero/O confusion |
| sample_hi_004.jpg | 0.511 | `He` | Fragment |
| sample_hi_004.jpg | 0.524 | `णA` | Devanagari fragment |
| sample_hi_005.jpg | 0.599 | `4110(` | Postal code |
| sample_hi_005.jpg | 0.576 | `Fs 541.0O` | Amount field |
| sample_mr_001.jpg | 0.596 | `OoOOO-0OOOO` | Phone number: zeros and O confused |
| sample_mr_001.jpg | 0.597 | `120o0 Ik` | Amount field |
| sample_mr_001.jpg | 0.552 | `s.` | Fragment from "Rs." label |
| sample_mr_002.jpg | 0.587 | `411१` | Postal code with Devanagari digit |
| sample_mr_002.jpg | 0.523 | `णA` | Devanagari fragment |
| sample_mr_003.jpg | 0.556 | `N-` | Fragment |
| sample_mr_003.jpg | 0.537 | `गty` | Devanagari ग + "ty" (from "Qty") |
| sample_mr_003.jpg | 0.600 | `TAo.O` | Total amount field |
| sample_mr_003.jpg | 0.577 | `-` | Separator |
| sample_mr_003.jpg | 0.501 | `He` | Fragment |
| sample_mr_004.jpg | 0.539 | `Dly` | "Qty" misread |
| sample_mr_004.jpg | 0.531 | `k` | Fragment |
| sample_mr_004.jpg | 0.571 | `णA` | Devanagari fragment |
| sample_mr_004.jpg | 0.588 | `Fs E81.0O` | Amount field |
| sample_mr_005.jpg | 0.594 | `Ik 1e.7` | Amount field |

**Pattern:** Low-confidence lines cluster in two areas: (1) any Latin text near Devanagari text — the `'hi'` model struggles when both scripts appear on the same line, and (2) amount/number fields where `0` and `O` are confused and trailing zeros get dropped or garbled.

---

## 7. Recommendation

**From JSON:** "Mixed results. Review per-language confidence and consider image quality improvements."

**Commentary:**

English results are excellent (avg 0.977, all fields detected) and are production-ready on clean printed text. No pre-processing is needed for English-only bills on the current synthetic test set.

Hindi and Marathi results are acceptable but need improvement before Stage 1:

1. **GSTIN and date regex need fuzzy matching.** The OCR reads `27AABCU9603R1ZM` as `27AAEUGEO3H1ZM` — the structure is preserved but individual characters are wrong. A regex that tolerates 2–3 character substitutions (or an edit-distance check on the candidate string) would recover most GSTIN values.

2. **Mixed-script lines are the main failure mode.** Lines that contain both Devanagari and Latin characters (item names with Latin numbers, the table header "Qty") produce the most errors and low-confidence detections. Two approaches to try in Stage 1: (a) run a second English-language OCR pass on bounding boxes that contain mostly numbers/Latin, and (b) use the bounding box Y-coordinates to separate the Devanagari header area from the Latin table rows before OCR.

3. **Font quality matters.** These bills use Pillow's built-in default bitmap font, which renders Devanagari as individual disconnected pixels without proper conjunct ligatures or matras. Real printed bills use proper Devanagari fonts. Expected accuracy on real bills with correct fonts should be higher. A test with real scanned bills or a proper Devanagari TTF font (e.g. Noto Sans Devanagari) should be run before drawing conclusions about production accuracy.

4. **Invoice number detection (53.3%)** is inconsistent because the Hindi and Marathi bills partially corrupt the invoice number value through character substitutions, so the regex `INV-[0-9]{4}-[0-9]+` fails to match garbled variants like `INV-2021-00E`. Wider pattern matching will recover some of these.

---

## 8. Known Limitations

1. **Synthetic vs real bills.** These images are generated by `generate_bills.py` using Pillow's default 10px bitmap font at 72 DPI. Real shop bills are photographed at angles, have varying ink quality, smudging, thermal paper degradation, and printed fonts that differ from bitmap rendering. Accuracy on real bills will differ — likely better for large printed fonts, worse for handwritten additions or faded thermal paper.

2. **Devanagari font rendering.** Pillow's default font cannot render proper Devanagari ligatures. The characters appear as isolated glyphs without connecting matras. This makes the synthetic Hindi/Marathi test harder than a real printed bill using a proper font like Noto Sans Devanagari, Mangal, or Kohinoor. The 0.782 average confidence for Hindi likely underestimates what PaddleOCR would achieve on properly typeset text.

3. **Same model for Hindi and Marathi.** PaddleOCR uses the same `'hi'` (Devanagari) model for both languages. Marathi has some script features (ळ, ण, ऱ) that differ from standard Hindi, and the model may handle these less reliably. The confidence difference (Hindi 0.782 vs Marathi 0.783) is negligible here but may widen on real data with Marathi-specific conjuncts.

4. **No image pre-processing applied.** The test script passes images directly to PaddleOCR without any straightening, contrast enhancement, or noise reduction. Stage 1 (image pre-processing with OpenCV) is expected to improve Devanagari scores.

5. **Field detection uses regex only.** The field detection rates in this report reflect simple regex matching on joined OCR text. Positional/bounding-box extraction (planned for Stage 1) will give different and more accurate field detection rates.

6. **CPU-only, single thread.** Processing time of ~1–2 seconds per bill on CPU. A production server or GPU would be significantly faster.

---

*Report generated from `ocr_test_results.json` (test_date: 2026-12-30T00:05:11). No results were invented.*
