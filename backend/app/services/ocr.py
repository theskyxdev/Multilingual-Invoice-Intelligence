"""
OCR service using PaddleOCR for multilingual invoice text extraction.

Key decisions:
- lang='en' gives best results for printed Latin text (English, mixed Hindi/English bills).
- Detections are sorted top-to-bottom, left-to-right so raw_text reads in document order.
- Small images are upscaled before OCR to improve detection on low-res uploads.
- The singleton is created once and reused across requests.
"""
import json
import os
import time
from typing import List, Dict, Any

import cv2
import numpy as np

_paddle_ocr = None


def get_ocr_engine() -> Any:
    """Lazy singleton PaddleOCR instance."""
    global _paddle_ocr
    if _paddle_ocr is None:
        from paddleocr import PaddleOCR
        _paddle_ocr = PaddleOCR(
            use_angle_cls=True,
            lang='en',         # Best for English + mixed Latin/Devanagari invoices
            use_gpu=False,
            show_log=False,
            det_db_score_mode='slow',   # higher recall
            rec_batch_num=6,
        )
    return _paddle_ocr


def detect_language(text: str) -> str:
    """
    Detect primary script.
    Returns 'hi' if >25% of non-whitespace chars are Devanagari, else 'en'.
    """
    if not text:
        return 'en'
    chars = [c for c in text if not c.isspace()]
    if not chars:
        return 'en'
    deva = sum(1 for c in chars if 0x0900 <= ord(c) <= 0x097F)
    return 'hi' if deva / len(chars) > 0.25 else 'en'


def _upscale_if_small(image_path: str) -> str:
    """
    If the image is smaller than 800px on its shorter side, upscale 2x and
    save a temp file. Returns path to use for OCR (may be original or temp).
    """
    img = cv2.imread(image_path)
    if img is None:
        return image_path
    h, w = img.shape[:2]
    if min(h, w) >= 800:
        return image_path
    # Upscale 2x with INTER_CUBIC for quality
    upscaled = cv2.resize(img, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
    temp_path = image_path + '_upscaled.jpg'
    cv2.imwrite(temp_path, upscaled, [cv2.IMWRITE_JPEG_QUALITY, 95])
    return temp_path


def run_ocr(image_path: str, languages: List[str] = None) -> Dict[str, Any]:
    """
    Run PaddleOCR on the given image file.

    Returns:
        {
          'raw_text': str,            # all lines joined by newline, top-to-bottom order
          'detections': list,         # [{text, bbox, confidence}, ...]
          'language': str,            # 'en' | 'hi'
          'duration_ms': float,
          'error': str | None
        }
    """
    start = time.perf_counter()

    if not os.path.exists(image_path):
        return {'raw_text': '', 'detections': [], 'language': 'en',
                'duration_ms': 0, 'error': f'File not found: {image_path}'}

    temp_path = None
    try:
        # Upscale small images
        ocr_path = _upscale_if_small(image_path)
        if ocr_path != image_path:
            temp_path = ocr_path

        engine = get_ocr_engine()
        result = engine.ocr(ocr_path, cls=True)

        detections = []
        if result and result[0]:
            for line in result[0]:
                box_points = line[0]   # [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]
                text       = line[1][0]
                confidence = float(line[1][1])
                detections.append({'text': text, 'bbox': box_points, 'confidence': confidence})

        # Sort top-to-bottom then left-to-right for natural reading order
        def _top(d):
            b = d['bbox']
            try:
                return (float(b[0][1]), float(b[0][0]))
            except Exception:
                return (0, 0)

        detections.sort(key=_top)
        raw_text = '\n'.join(d['text'] for d in detections)
        language  = detect_language(raw_text)

        return {
            'raw_text': raw_text,
            'detections': detections,
            'language': language,
            'duration_ms': (time.perf_counter() - start) * 1000,
            'error': None,
        }

    except Exception as e:
        return {
            'raw_text': '', 'detections': [], 'language': 'en',
            'duration_ms': (time.perf_counter() - start) * 1000,
            'error': str(e),
        }
    finally:
        # Clean up temp upscaled file
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass
