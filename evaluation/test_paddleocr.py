"""
PaddleOCR Evaluation Script for Multilingual Invoice Intelligence

Tests PaddleOCR on English, Hindi and Marathi invoice samples.
Measures confidence, processing time, and field detection accuracy.

Stage 0: Initial OCR validation before building the full app.
"""

import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    from paddleocr import PaddleOCR
    import paddleocr
    PADDLEOCR_AVAILABLE = True
except ImportError:
    PADDLEOCR_AVAILABLE = False


def initialize_ocr() -> Dict[str, PaddleOCR]:
    """
    Initialize PaddleOCR instances for each language.
    
    Note: PaddleOCR uses 'hi' for both Hindi and Marathi since both use Devanagari script.
    On first run, this will download language models (~500MB per language).
    
    Returns:
        Dictionary mapping language codes to OCR instances.
    """
    if not PADDLEOCR_AVAILABLE:
        print("ERROR: PaddleOCR not found. Run: pip install -r requirements.txt")
        exit(1)
    
    print("Initializing PaddleOCR instances (use_gpu=False for Windows laptop)...")
    print("Note: First run will download language models (~500MB per language)")
    
    try:
        ocr_en = PaddleOCR(use_angle_cls=True, lang='en', use_gpu=False, show_log=False)
        # Hindi and Marathi both use Devanagari script, so both use 'hi' model
        ocr_hi = PaddleOCR(use_angle_cls=True, lang='hi', use_gpu=False, show_log=False)
        ocr_mr = PaddleOCR(use_angle_cls=True, lang='hi', use_gpu=False, show_log=False)
        
        print("✓ OCR instances initialized successfully\n")
        return {
            'en': ocr_en,
            'hi': ocr_hi,
            'mr': ocr_mr
        }
    except Exception as e:
        print(f"ERROR: Failed to initialize PaddleOCR: {e}")
        print("Run with internet access on first run to download models (~500MB per language).")
        exit(1)


def check_fields(text: str) -> Dict[str, bool]:
    """
    Check if key invoice fields are detected in the OCR text using regex.
    
    Args:
        text: Combined OCR text output
        
    Returns:
        Dictionary with boolean flags for each field type
    """
    return {
        'gstin': bool(re.search(r'[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[0-9A-Z]{3}', text)),
        'invoice_number': bool(re.search(r'INV[-/][0-9]{4}[-/][0-9]+', text, re.IGNORECASE)),
        'date': bool(re.search(r'\d{2}[/\-]\d{2}[/\-]\d{2,4}', text)),
        'total': bool(re.search(r'(total|TOTAL|कुल|एकूण)', text, re.IGNORECASE))
    }


def process_bill(ocr: PaddleOCR, bill_meta: Dict, sample_data_dir: Path) -> Dict:
    """
    Process a single bill image with PaddleOCR.
    
    Args:
        ocr: PaddleOCR instance for the bill's language
        bill_meta: Bill metadata from labels.json
        sample_data_dir: Path to sample_data directory
        
    Returns:
        Dictionary containing OCR results and metrics
    """
    filename = bill_meta['filename']
    language = bill_meta['language']
    # generate_bills.py saves into bills/{lang_code}/{filename}
    image_path = str(sample_data_dir / 'bills' / language / filename)
    
    result = {
        'filename': filename,
        'language': language,
        'processing_time_sec': 0.0,
        'success': False,
        'error': None,
        'ocr_lines': [],
        'raw_text_joined': '',
        'avg_confidence': 0.0,
        'min_confidence': 1.0,
        'line_count': 0,
        'low_confidence_lines': [],
        'field_checks': {}
    }
    
    # Check if image file exists
    if not os.path.exists(image_path):
        result['error'] = f"Image file not found: {image_path}"
        return result
    
    try:
        # Time the OCR processing
        start_time = time.perf_counter()
        ocr_result = ocr.ocr(image_path, cls=True)
        end_time = time.perf_counter()
        
        result['processing_time_sec'] = round(end_time - start_time, 3)
        
        # Extract lines from OCR result
        # PaddleOCR returns: [[[bbox], (text, confidence)], ...]
        if ocr_result and ocr_result[0]:
            text_lines = []
            confidences = []
            
            for line in ocr_result[0]:
                bbox = line[0]  # [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]
                text = line[1][0]
                confidence = line[1][1]
                
                ocr_line = {
                    'text': text,
                    'confidence': round(confidence, 3),
                    'bbox': bbox
                }
                result['ocr_lines'].append(ocr_line)
                text_lines.append(text)
                confidences.append(confidence)
                
                # Track low confidence lines
                if confidence < 0.60:
                    result['low_confidence_lines'].append({
                        'text': text,
                        'confidence': round(confidence, 3)
                    })
            
            result['raw_text_joined'] = '\n'.join(text_lines)
            result['line_count'] = len(text_lines)
            
            if confidences:
                result['avg_confidence'] = round(sum(confidences) / len(confidences), 3)
                result['min_confidence'] = round(min(confidences), 3)
            
            # Check field detection
            result['field_checks'] = check_fields(result['raw_text_joined'])
            result['success'] = True
        else:
            result['error'] = "OCR returned no results"
            
    except Exception as e:
        result['error'] = str(e)
    
    return result


def compute_summary(results: List[Dict]) -> Dict:
    """
    Compute summary statistics from all bill processing results.
    
    Args:
        results: List of bill processing results
        
    Returns:
        Dictionary containing summary statistics
    """
    successful = [r for r in results if r['success']]
    failed = [r for r in results if not r['success']]
    
    # Group by language
    language_stats = {}
    for lang in ['en', 'hi', 'mr']:
        lang_results = [r for r in results if r['language'] == lang]
        lang_success = [r for r in lang_results if r['success']]
        
        if lang_success:
            avg_conf = sum(r['avg_confidence'] for r in lang_success) / len(lang_success)
            avg_time = sum(r['processing_time_sec'] for r in lang_success) / len(lang_success)
        else:
            avg_conf = 0.0
            avg_time = 0.0
        
        language_stats[lang] = {
            'tested': len(lang_results),
            'successful': len(lang_success),
            'avg_confidence': round(avg_conf, 3),
            'avg_time_sec': round(avg_time, 2)
        }
    
    # Compute field detection rates
    field_detection = {
        'gstin': 0,
        'invoice_number': 0,
        'date': 0,
        'total': 0
    }
    
    for result in successful:
        for field, detected in result['field_checks'].items():
            if detected:
                field_detection[field] += 1
    
    # Generate recommendation
    recommendation = generate_recommendation(language_stats, len(failed), len(results))
    
    return {
        'total_bills': len(results),
        'successful': len(successful),
        'failed': len(failed),
        'language_summary': language_stats,
        'field_detection_rates': field_detection,
        'failed_bills': [{'filename': r['filename'], 'error': r['error']} for r in failed],
        'low_confidence_bills': [
            {'filename': r['filename'], 'avg_confidence': r['avg_confidence']}
            for r in successful if r['avg_confidence'] < 0.60
        ],
        'recommendation': recommendation
    }


def generate_recommendation(language_stats: Dict, failed_count: int, total_count: int) -> str:
    """
    Generate a recommendation based on test results.
    
    Args:
        language_stats: Statistics by language
        failed_count: Number of failed bills
        total_count: Total number of bills tested
        
    Returns:
        Recommendation string
    """
    # Check for high failure rate
    if failed_count > 3:
        return "ERROR: Too many failures. Check PaddleOCR installation and language model downloads."
    
    # Check for low confidence by language
    low_conf_languages = []
    for lang, stats in language_stats.items():
        if stats['successful'] > 0 and stats['avg_confidence'] < 0.60:
            low_conf_languages.append(lang)
    
    if low_conf_languages:
        lang_list = ', '.join(low_conf_languages)
        return f"WARNING: Low confidence for {lang_list}. Consider image pre-processing or font quality."
    
    # Check if all languages have good confidence
    all_good = all(
        stats['avg_confidence'] > 0.80 
        for stats in language_stats.values() 
        if stats['successful'] > 0
    )
    
    if all_good:
        return "PaddleOCR looks viable. Proceed to Stage 1."
    else:
        return "Mixed results. Review per-language confidence and consider image quality improvements."


def print_summary(summary: Dict) -> None:
    """
    Print a formatted summary report to console.
    
    Args:
        summary: Summary statistics dictionary
    """
    print("\n" + "=" * 40)
    print("OCR TEST SUMMARY".center(40))
    print("=" * 40)
    
    print(f"Total bills tested: {summary['total_bills']}")
    print(f"Successful: {summary['successful']}   Failed: {summary['failed']}")
    
    print("\nBy language:")
    for lang, stats in summary['language_summary'].items():
        print(f"  {lang}: {stats['successful']}/{stats['tested']} success, "
              f"avg confidence: {stats['avg_confidence']:.3f}, "
              f"avg time: {stats['avg_time_sec']:.1f}s")
    
    if summary['failed_bills']:
        print("\nFailed bills:")
        for bill in summary['failed_bills']:
            print(f"  {bill['filename']} — Error: {bill['error']}")
    
    if summary['low_confidence_bills']:
        print("\nLow-confidence bills (mean < 0.60):")
        for bill in summary['low_confidence_bills']:
            print(f"  {bill['filename']} — avg confidence: {bill['avg_confidence']:.3f}")
    
    print("\nField detection rates:")
    total = summary['successful']
    for field, count in summary['field_detection_rates'].items():
        percentage = (count / total * 100) if total > 0 else 0
        print(f"  {field:15} {count}/{total} ({percentage:.1f}%)")
    
    print(f"\nRecommendation: {summary['recommendation']}")
    print("=" * 40 + "\n")


def save_results(summary: Dict, results: List[Dict], output_dir: Path) -> None:
    """
    Save complete results to JSON file.
    
    Args:
        summary: Summary statistics
        results: List of all bill processing results
        output_dir: Directory to save results
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / 'ocr_test_results.json'
    
    # Get PaddleOCR version
    try:
        paddleocr_version = paddleocr.__version__
    except AttributeError:
        paddleocr_version = "unknown"
    
    output_data = {
        'test_date': datetime.now().isoformat(),
        'paddleocr_version': paddleocr_version,
        'total_bills': summary['total_bills'],
        'successful': summary['successful'],
        'failed': summary['failed'],
        'language_summary': summary['language_summary'],
        'field_detection_rates': summary['field_detection_rates'],
        'recommendation': summary['recommendation'],
        'bills': results
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Results saved to: {output_path}")


def main() -> None:
    """
    Main function: orchestrate OCR testing on all sample bills.
    """
    # Set up paths
    script_dir = Path(__file__).parent
    sample_data_dir = script_dir / 'sample_data'
    labels_path = sample_data_dir / 'labels.json'
    bills_dir = sample_data_dir / 'bills'
    results_dir = script_dir / 'results'
    
    # Check for sample data
    if not bills_dir.exists() or not any(bills_dir.iterdir()):
        print("ERROR: No bills found. Run generate_bills.py first.")
        exit(1)
    
    if not labels_path.exists():
        print("ERROR: labels.json not found. Run generate_bills.py first.")
        exit(1)
    
    # Load labels
    with open(labels_path, 'r', encoding='utf-8') as f:
        labels_data = json.load(f)
    
    bills = labels_data.get('bills', [])
    
    if not bills:
        print("ERROR: No bills found in labels.json")
        exit(1)
    
    print(f"Found {len(bills)} bills to test\n")
    
    # Initialize OCR
    ocr_instances = initialize_ocr()
    
    # Process each bill
    results = []
    for i, bill_meta in enumerate(bills, 1):
        filename = bill_meta['filename']
        language = bill_meta['language']
        
        print(f"[{i}/{len(bills)}] Processing {filename} ({language})...", end=' ')
        
        ocr = ocr_instances[language]
        result = process_bill(ocr, bill_meta, sample_data_dir)
        results.append(result)
        
        if result['success']:
            print(f"✓ {result['processing_time_sec']:.2f}s, "
                  f"conf: {result['avg_confidence']:.3f}, "
                  f"lines: {result['line_count']}")
        else:
            print(f"✗ {result['error']}")
    
    # Compute summary
    summary = compute_summary(results)
    
    # Print summary report
    print_summary(summary)
    
    # Save results
    save_results(summary, results, results_dir)


if __name__ == '__main__':
    main()
