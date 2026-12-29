"""
OCR service using PaddleOCR for multilingual invoice text extraction.
"""
import json
import time
from typing import List, Dict, Any, Optional

# Module-level lazy singleton
_paddle_ocr = None


def get_ocr_engine(languages: List[str] = None) -> Any:
    """
    Get or create the PaddleOCR engine instance.
    Uses lazy initialization - the OCR engine is created only once and cached.
    
    Args:
        languages: List of language codes (currently only ['en', 'hi'] supported)
        
    Returns:
        PaddleOCR instance (cached after first creation)
    """
    global _paddle_ocr
    
    if _paddle_ocr is None:
        # PaddleOCR 2.7.3 uses lang='ch' as the multi-script base model
        # that handles Devanagari alongside Latin
        from paddleocr import PaddleOCR
        _paddle_ocr = PaddleOCR(
            use_angle_cls=True,
            lang='ch',  # Use Chinese model which supports multiple scripts including Devanagari
            use_gpu=False,
            show_log=False
        )
    
    return _paddle_ocr


def detect_language(text: str) -> str:
    """
    Detect the primary language of the given text.
    
    Counts Devanagari script characters (U+0900-U+097F). If more than 30% of
    non-whitespace characters are Devanagari, returns 'hi', otherwise 'en'.
    
    Args:
        text: Input text to analyze
        
    Returns:
        Language code: 'hi' for Hindi, 'en' for English
    """
    if not text:
        return 'en'
    
    # Count non-whitespace characters
    non_whitespace = [c for c in text if not c.isspace()]
    if not non_whitespace:
        return 'en'
    
    # Count Devanagari characters (U+0900-U+097F)
    devanagari_count = 0
    for char in non_whitespace:
        code_point = ord(char)
        if 0x0900 <= code_point <= 0x097F:
            devanagari_count += 1
    
    # Calculate percentage
    devanagari_ratio = devanagari_count / len(non_whitespace)
    
    # If more than 30% are Devanagari, classify as Hindi
    return 'hi' if devanagari_ratio > 0.30 else 'en'


def run_ocr(image_path: str, languages: List[str] = None) -> Dict[str, Any]:
    """
    Run PaddleOCR on the given image.
    
    Args:
        image_path: Path to the image file
        languages: List of language codes (currently not used, PaddleOCR uses 'ch')
        
    Returns:
        Dictionary with:
        - raw_text: All detected text joined by newlines
        - detections: List of dicts with text, bbox, confidence
        - language: Detected language ('en' or 'hi')
        - duration_ms: Time taken for OCR in milliseconds
        - error: Error message if any, None otherwise
    """
    languages = languages or ['en', 'hi']
    start_time = time.perf_counter()
    
    try:
        # Check if file exists
        import os
        if not os.path.exists(image_path):
            duration_ms = (time.perf_counter() - start_time) * 1000
            return {
                'raw_text': '',
                'detections': [],
                'language': 'en',
                'duration_ms': duration_ms,
                'error': f'File not found: {image_path}'
            }
        
        # Get OCR engine
        ocr_engine = get_ocr_engine(languages)
        
        # Run OCR
        result = ocr_engine.ocr(image_path, cls=True)
        
        # Process results
        detections = []
        text_lines = []
        
        if result and result[0]:
            for line in result[0]:
                # PaddleOCR format: [[box_points], (text, confidence)]
                box_points = line[0]
                text = line[1][0]
                confidence = line[1][1]
                
                detections.append({
                    'text': text,
                    'bbox': box_points,
                    'confidence': float(confidence)
                })
                text_lines.append(text)
        
        # Join all text with newlines
        raw_text = '\n'.join(text_lines)
        
        # Detect language
        language = detect_language(raw_text)
        
        duration_ms = (time.perf_counter() - start_time) * 1000
        
        return {
            'raw_text': raw_text,
            'detections': detections,
            'language': language,
            'duration_ms': duration_ms,
            'error': None
        }
        
    except Exception as e:
        duration_ms = (time.perf_counter() - start_time) * 1000
        return {
            'raw_text': '',
            'detections': [],
            'language': 'en',
            'duration_ms': duration_ms,
            'error': str(e)
        }