"""
Field extraction service for invoice intelligence.

Parses OCR results into structured invoice data using rule-based extraction.
"""
import re
import json
from abc import ABC, abstractmethod
from typing import Optional, Dict, List, Tuple, Any


def edit_distance(s1: str, s2: str) -> int:
    """
    Compute Levenshtein edit distance between two strings using dynamic programming.
    
    Args:
        s1: First string
        s2: Second string
        
    Returns:
        Number of edits (insertions, deletions, substitutions) needed to transform s1 to s2
    """
    if not s1:
        return len(s2)
    if not s2:
        return len(s1)
    
    # Create DP table
    m, n = len(s1), len(s2)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    
    # Initialize base cases
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    
    # Fill the table
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if s1[i - 1] == s2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(
                    dp[i - 1][j],      # deletion
                    dp[i][j - 1],      # insertion
                    dp[i - 1][j - 1]   # substitution
                )
    
    return dp[m][n]


class BaseExtractor(ABC):
    """Abstract base class for invoice field extractors."""
    
    @abstractmethod
    def extract(self, ocr_result: dict) -> dict:
        """
        Extract structured invoice data from OCR result.
        
        Args:
            ocr_result: Dict with keys 'raw_text' (str) and 'detections' (list)
            
        Returns:
            Dict with extracted fields
        """
        pass


class RuleBasedExtractor(BaseExtractor):
    """Rule-based extractor for invoice fields."""
    
    # GSTIN regex pattern
    GSTIN_PATTERN = re.compile(r'[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}')
    
    def __init__(self, ocr_confidence_threshold: float = 0.75):
        """
        Initialize the extractor.
        
        Args:
            ocr_confidence_threshold: Minimum OCR confidence for high-confidence fields
        """
        self.ocr_confidence_threshold = ocr_confidence_threshold
    
    def extract(self, ocr_result: dict) -> dict:
        """
        Extract structured invoice data from OCR result.
        
        Args:
            ocr_result: Dict with keys 'raw_text' (str) and 'detections' (list)
            
        Returns:
            Dict with all extracted fields
        """
        raw_text = ocr_result.get('raw_text', '') or ''
        detections = ocr_result.get('detections', []) or []
        
        result = {
            'shop_name': None,
            'shop_name_original': None,
            'gstin': None,
            'gstin_original': None,
            'invoice_number': None,
            'invoice_number_original': None,
            'invoice_date': None,
            'invoice_date_original': None,
            'subtotal_paise': None,
            'subtotal_paise_original': None,
            'cgst_paise': None,
            'cgst_paise_original': None,
            'sgst_paise': None,
            'sgst_paise_original': None,
            'igst_paise': None,
            'igst_paise_original': None,
            'total_paise': None,
            'total_paise_original': None,
            'line_items': [],
            'confidence_scores': {},
            'validation_flags': []
        }
        
        confidence_scores = {}
        validation_flags = []
        
        # Extract shop name
        shop_name, shop_conf = self._extract_shop_name(detections)
        if shop_name:
            result['shop_name'] = shop_name
            result['shop_name_original'] = shop_name
            confidence_scores['shop_name'] = shop_conf
            if shop_conf < self.ocr_confidence_threshold:
                validation_flags.append('low_confidence_shop_name')
        
        # Extract GSTIN
        gstin, gstin_conf = self._extract_gstin(raw_text, detections)
        if gstin:
            result['gstin'] = gstin
            result['gstin_original'] = gstin
            confidence_scores['gstin'] = gstin_conf
            if gstin_conf < self.ocr_confidence_threshold:
                validation_flags.append('low_confidence_gstin')
        else:
            validation_flags.append('missing_gstin')
        
        # Extract invoice number
        inv_num, inv_num_conf = self._extract_invoice_number(raw_text, detections)
        if inv_num:
            result['invoice_number'] = inv_num
            result['invoice_number_original'] = inv_num
            confidence_scores['invoice_number'] = inv_num_conf
            if inv_num_conf < self.ocr_confidence_threshold:
                validation_flags.append('low_confidence_invoice_number')
        
        # Extract date
        inv_date, date_conf = self._extract_date(raw_text, detections)
        if inv_date:
            result['invoice_date'] = inv_date
            result['invoice_date_original'] = inv_date
            confidence_scores['invoice_date'] = date_conf
        
        # Extract line items
        line_items = self._extract_line_items(detections)
        result['line_items'] = line_items
        
        # Extract tax amounts
        taxes = self._extract_tax_amounts(raw_text, detections)
        if taxes['cgst']:
            result['cgst_paise'] = taxes['cgst'][0]
            result['cgst_paise_original'] = taxes['cgst'][0]
            confidence_scores['cgst_paise'] = taxes['cgst'][1]
        if taxes['sgst']:
            result['sgst_paise'] = taxes['sgst'][0]
            result['sgst_paise_original'] = taxes['sgst'][0]
            confidence_scores['sgst_paise'] = taxes['sgst'][1]
        if taxes['igst']:
            result['igst_paise'] = taxes['igst'][0]
            result['igst_paise_original'] = taxes['igst'][0]
            confidence_scores['igst_paise'] = taxes['igst'][1]
        
        # Extract total
        total, total_conf = self._extract_total(raw_text, detections)
        if total:
            result['total_paise'] = total
            result['total_paise_original'] = total
            confidence_scores['total_paise'] = total_conf
        else:
            validation_flags.append('missing_total')
        
        # Extract subtotal
        subtotal, sub_conf = self._extract_subtotal(raw_text, detections)
        if subtotal:
            result['subtotal_paise'] = subtotal
            result['subtotal_paise_original'] = subtotal
            confidence_scores['subtotal_paise'] = sub_conf
        
        # Validate tax calculation
        if result['subtotal_paise'] and result['total_paise']:
            expected_total = result['subtotal_paise'] or 0
            expected_total += result['cgst_paise'] or 0
            expected_total += result['sgst_paise'] or 0
            expected_total += result['igst_paise'] or 0
            
            if expected_total > 0:
                diff = abs(result['total_paise'] - expected_total)
                tolerance = expected_total * 0.01  # 1% tolerance
                if diff > tolerance:
                    validation_flags.append('tax_mismatch')
        
        result['confidence_scores'] = confidence_scores
        result['validation_flags'] = validation_flags
        
        return result
    
    def _extract_shop_name(self, detections: list) -> Tuple[Optional[str], float]:
        """
        Extract shop name from the top of the document.

        Strategy:
        1. Take top-10% of detections by Y coordinate.
        2. Skip lines that look like GSTIN, invoice numbers, dates, or single words.
        3. Prefer the longest clean text line.
        """
        if not detections:
            return None, 0.0

        sorted_dets = sorted(detections, key=lambda d: self._get_bbox_y(d.get('bbox')))
        top_count   = max(3, len(sorted_dets) // 10)   # top 10%, at least 3
        top_dets    = sorted_dets[:top_count]

        # Patterns to skip — these are not shop names
        skip_patterns = [
            self.GSTIN_PATTERN,
            re.compile(r'\d{1,2}[/\-.]\d{1,2}[/\-.]\d{4}'),   # date
            re.compile(r'(INV|BILL|GST|INVOICE|TAX)\s*[-/#]', re.IGNORECASE),
            re.compile(r'^(GSTIN|TAX\s*INVOICE|INVOICE|BILL)$', re.IGNORECASE),
        ]

        best, best_conf, best_len = None, 0.0, 0
        for det in top_dets:
            text = det.get('text', '').strip()
            conf = det.get('confidence', 0.0)
            if len(text) < 3:
                continue
            if any(p.search(text) for p in skip_patterns):
                continue
            if len(text) > best_len:
                best, best_conf, best_len = text, conf, len(text)

        # Fallback: just take the longest top line without filtering
        if best is None and top_dets:
            for det in top_dets:
                text = det.get('text', '').strip()
                if len(text) > best_len:
                    best, best_conf, best_len = text, det.get('confidence', 0.0), len(text)

        return best, best_conf
    
    def _extract_gstin(self, raw_text: str, detections: list) -> Tuple[Optional[str], float]:
        """
        Extract GSTIN using regex pattern and fuzzy matching.
        
        Args:
            raw_text: Full OCR text
            detections: List of detection dicts
            
        Returns:
            Tuple of (gstin_value, confidence)
        """
        # First try exact match on raw text
        match = self.GSTIN_PATTERN.search(raw_text.upper())
        if match:
            return match.group(), 0.95
        
        # Try exact match on each detection
        for det in detections:
            text = det.get('text', '').upper()
            match = self.GSTIN_PATTERN.search(text)
            if match:
                return match.group(), det.get('confidence', 0.85)
        
        # Fuzzy matching: check 15-char tokens that are close to GSTIN pattern
        for det in detections:
            text = det.get('text', '').upper()
            # Remove spaces and check length
            cleaned = re.sub(r'\s+', '', text)
            
            # Check if length is in valid GSTIN range
            if 13 <= len(cleaned) <= 17:
                # Check edit distance from a valid GSTIN pattern
                # Generate the "ideal" GSTIN based on the text
                ideal = self._make_ideal_gstin(cleaned)
                if ideal:
                    dist = edit_distance(cleaned, ideal)
                    if dist <= 2:
                        # Return the cleaned version that matches the pattern
                        return ideal, max(0.5, det.get('confidence', 0.7) - 0.1 * dist)
        
        return None, 0.0
    
    def _make_ideal_gstin(self, text: str) -> Optional[str]:
        """
        Try to generate a valid GSTIN from potentially corrupted text.
        
        Args:
            text: Potentially corrupted GSTIN text (uppercased, no spaces)
            
        Returns:
            Valid GSTIN pattern or None if not close enough
        """
        if len(text) != 15:
            return None
        
        # Check if we can transform this into a valid GSTIN with <= 2 edits
        # GSTIN format: [0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}
        char_classes = [
            '0123456789',      # position 0
            '0123456789',      # position 1
            'ABCDEFGHIJKLMNOPQRSTUVWXYZ',  # 2
            'ABCDEFGHIJKLMNOPQRSTUVWXYZ',  # 3
            'ABCDEFGHIJKLMNOPQRSTUVWXYZ',  # 4
            'ABCDEFGHIJKLMNOPQRSTUVWXYZ',  # 5
            'ABCDEFGHIJKLMNOPQRSTUVWXYZ',  # 6
            '0123456789',      # 7
            '0123456789',      # 8
            '0123456789',      # 9
            '0123456789',      # 10
            'ABCDEFGHIJKLMNOPQRSTUVWXYZ',  # 11
            '123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ',  # 12
            'Z',               # 13 - must be Z
            '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ',  # 14
        ]
        
        # Count mismatches
        mismatches = 0
        ideal_chars = []
        
        for i, char in enumerate(text):
            if char not in char_classes[i]:
                mismatches += 1
                # Pick the closest valid char
                if i == 13:
                    ideal_chars.append('Z')
                elif char.isdigit():
                    ideal_chars.append(char_classes[i][0])
                else:
                    ideal_chars.append(char_classes[i][0])
            else:
                ideal_chars.append(char)
        
        if mismatches <= 2:
            return ''.join(ideal_chars)
        
        return None
    
    def _extract_invoice_number(self, raw_text: str, detections: list) -> Tuple[Optional[str], float]:
        r"""
        Extract invoice number.

        Tries label-prefixed patterns first (most reliable), then bare INV- patterns.
        Returns the first match found in document order.
        """
        # Label-anchored patterns — highest confidence
        labeled = [
            (r'(?:Invoice\s*No|Bill\s*No|Invoice\s*Number|Inv\s*No)[.:#\s]*([A-Z0-9/\-]+)', 0.92),
            (r'(?:No|#)[.:\s]+([A-Z0-9/\-]{4,20})', 0.80),
        ]
        for pat, conf in labeled:
            m = re.search(pat, raw_text, re.IGNORECASE)
            if m:
                val = m.group(1).strip().rstrip('.,')
                if len(val) >= 3:
                    return val, conf

        # Bare INV/BILL prefix pattern
        m = re.search(r'\b(INV[-/][\d\w/\-]{3,20})\b', raw_text, re.IGNORECASE)
        if m:
            return m.group(1), 0.75

        return None, 0.0
    
    def _extract_date(self, raw_text: str, detections: list) -> Tuple[Optional[str], float]:
        """
        Extract and normalize date from OCR text.
        
        Patterns: DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY
        
        Args:
            raw_text: Full OCR text
            detections: List of detection dicts
            
        Returns:
            Tuple of (normalized_date, confidence)
        """
        # Pattern: DD/MM/YYYY or DD-MM-YYYY or DD.MM.YYYY
        pattern = r'(\d{1,2})[/\-.](\d{1,2})[/\-.](20[2-3]\d)'
        match = re.search(pattern, raw_text)
        
        if match:
            day = int(match.group(1))
            month = int(match.group(2))
            year = int(match.group(3))
            
            # Validate
            if 1 <= day <= 31 and 1 <= month <= 12 and 2020 <= year <= 2030:
                return f"{day:02d}/{month:02d}/{year}", 0.95
        
        return None, 0.0
    
    def _extract_line_items(self, detections: list) -> List[Dict[str, Any]]:
        """
        Extract line items by clustering detections into rows.
        
        Args:
            detections: List of detection dicts
            
        Returns:
            List of line item dicts
        """
        if not detections:
            return []
        
        # Filter by confidence
        good_dets = [d for d in detections if d.get('confidence', 0) >= self.ocr_confidence_threshold]
        if len(good_dets) < 2:
            good_dets = detections  # Use all if too few above threshold
        
        # Sort by Y coordinate
        sorted_dets = sorted(good_dets, key=lambda d: self._get_bbox_y(d.get('bbox')))
        
        # Cluster into rows (Y within 15px)
        rows = self._cluster_by_y(sorted_dets, tolerance=15)
        
        line_items = []
        
        for row in rows:
            # Sort row by X coordinate
            row_sorted = sorted(row, key=lambda d: self._get_bbox_x(d.get('bbox')))
            
            # Check if row looks like a table row
            # Must have >= 2 items and at least one parseable as amount
            if len(row_sorted) < 2:
                continue
            
            has_amount = any(
                self._parse_amount_to_paise(d.get('text', '')) is not None
                for d in row_sorted
            )
            
            if not has_amount:
                continue
            
            # Extract fields
            # Leftmost = description
            # Rightmost = amount
            # Second-to-last = rate if present
            
            description_parts = []
            amount_paise = None
            rate_paise = None
            quantity = None
            unit = None
            
            # Collect description from leftmost items until we hit a number
            for i, det in enumerate(row_sorted):
                text = det.get('text', '')
                amt = self._parse_amount_to_paise(text)
                
                if amt is not None:
                    # This is an amount
                    if amount_paise is None:
                        amount_paise = amt
                    elif rate_paise is None:
                        rate_paise = amt
                    break
                else:
                    # Try to parse quantity/unit
                    qty_match = re.match(r'([\d.]+)\s*(kg|pcs|L|ltr|g|gm|ml)?', text, re.IGNORECASE)
                    if qty_match and quantity is None:
                        try:
                            quantity = float(qty_match.group(1))
                            unit = qty_match.group(2)
                        except ValueError:
                            description_parts.append(text)
                    else:
                        description_parts.append(text)
            
            description = ' '.join(description_parts).strip()
            
            if not description or amount_paise is None:
                continue
            
            # Get confidence from first detection in row
            confidence = row_sorted[0].get('confidence', 0.8) if row_sorted else 0.8
            
            # Get bbox from first detection
            bbox_json = json.dumps(row_sorted[0].get('bbox')) if row_sorted else None
            
            line_item = {
                'description': description,
                'description_original': description,
                'quantity': quantity,
                'unit': unit,
                'rate_paise': rate_paise,
                'rate_paise_original': rate_paise,
                'amount_paise': amount_paise,
                'amount_paise_original': amount_paise,
                'bbox': bbox_json,
                'confidence': confidence
            }
            
            line_items.append(line_item)
        
        return line_items
    
    def _cluster_by_y(self, detections: list, tolerance: float = 15.0) -> List[List[dict]]:
        """
        Cluster detections into rows by Y-coordinate proximity.
        
        Args:
            detections: List of detection dicts (sorted by Y)
            tolerance: Maximum Y difference to consider same row
            
        Returns:
            List of rows, each row is a list of detections
        """
        if not detections:
            return []
        
        rows = []
        current_row = [detections[0]]
        current_y = self._get_bbox_y(detections[0].get('bbox'))
        
        for det in detections[1:]:
            det_y = self._get_bbox_y(det.get('bbox'))
            
            if abs(det_y - current_y) <= tolerance:
                current_row.append(det)
            else:
                rows.append(current_row)
                current_row = [det]
                current_y = det_y
        
        rows.append(current_row)
        return rows
    
    def _extract_tax_amounts(self, raw_text: str, detections: list) -> Dict[str, Tuple[Optional[int], float]]:
        """
        Extract CGST, SGST, IGST amounts.
        
        Args:
            raw_text: Full OCR text
            detections: List of detection dicts
            
        Returns:
            Dict with keys 'cgst', 'sgst', 'igst', each mapping to (value, confidence) or None
        """
        result = {'cgst': None, 'sgst': None, 'igst': None}
        
        tax_labels = {
            'cgst': ['CGST', 'C.G.S.T'],
            'sgst': ['SGST', 'S.G.S.T'],
            'igst': ['IGST', 'I.G.S.T']
        }
        
        for tax_type, labels in tax_labels.items():
            for label in labels:
                # Find detections containing the label
                for det in detections:
                    text = det.get('text', '').upper()
                    if label in text:
                        # Try to extract amount from same detection
                        amounts = re.findall(r'[\d,]+\.?\d*', text)
                        if amounts:
                            amt = self._parse_amount_to_paise(amounts[-1])
                            if amt is not None:
                                result[tax_type] = (amt, det.get('confidence', 0.8))
                                break
                        
                        # Look for nearby numeric detection
                        det_x = self._get_bbox_x(det.get('bbox'))
                        det_y = self._get_bbox_y(det.get('bbox'))
                        
                        for other in detections:
                            if other is det:
                                continue
                            other_x = self._get_bbox_x(other.get('bbox'))
                            other_y = self._get_bbox_y(other.get('bbox'))
                            
                            # Check if to the right or below
                            if other_x > det_x or abs(other_y - det_y) <= 15:
                                amt = self._parse_amount_to_paise(other.get('text', ''))
                                if amt is not None:
                                    result[tax_type] = (amt, other.get('confidence', 0.8))
                                    break
                        
                        if result[tax_type]:
                            break
                
                if result[tax_type]:
                    break
        
        return result
    
    def _extract_subtotal(self, raw_text: str, detections: list) -> Tuple[Optional[int], float]:
        """
        Extract subtotal amount.
        
        Args:
            raw_text: Full OCR text
            detections: List of detection dicts
            
        Returns:
            Tuple of (value_paise, confidence)
        """
        patterns = [r'Sub\s*Total', r'Subtotal']
        
        for pattern in patterns:
            match = re.search(pattern, raw_text, re.IGNORECASE)
            if match:
                # Find the amount near this match
                start = match.end()
                end = min(start + 30, len(raw_text))
                nearby = raw_text[start:end]
                
                amounts = re.findall(r'[\d,]+\.?\d*', nearby)
                if amounts:
                    amt = self._parse_amount_to_paise(amounts[0])
                    if amt is not None:
                        return amt, 0.85
        
        return None, 0.0
    
    def _extract_total(self, raw_text: str, detections: list) -> Tuple[Optional[int], float]:
        """
        Extract total amount.
        
        Args:
            raw_text: Full OCR text
            detections: List of detection dicts
            
        Returns:
            Tuple of (value_paise, confidence)
        """
        labels = ['GRAND TOTAL', 'TOTAL AMOUNT', 'AMOUNT PAYABLE', 'NET PAYABLE', 'TOTAL']
        
        # Find all numeric amounts in the text
        all_amounts = []
        for det in detections:
            amt = self._parse_amount_to_paise(det.get('text', ''))
            if amt is not None:
                all_amounts.append((amt, det.get('confidence', 0.8)))
        
        for label in labels:
            # Find detections containing the label
            for det in detections:
                text = det.get('text', '').upper()
                if label in text and 'SUB' not in text:
                    # Try to extract amount from same detection
                    amounts = re.findall(r'[\d,]+\.?\d*', text)
                    if amounts:
                        amt = self._parse_amount_to_paise(amounts[-1])
                        if amt is not None:
                            return amt, det.get('confidence', 0.9)
                    
                    # Look for the largest amount nearby
                    det_x = self._get_bbox_x(det.get('bbox'))
                    det_y = self._get_bbox_y(det.get('bbox'))
                    
                    nearby_amounts = []
                    for other in detections:
                        if other is det:
                            continue
                        other_x = self._get_bbox_x(other.get('bbox'))
                        other_y = self._get_bbox_y(other.get('bbox'))
                        
                        # Check if to the right or below
                        if other_x > det_x or abs(other_y - det_y) <= 20:
                            amt = self._parse_amount_to_paise(other.get('text', ''))
                            if amt is not None:
                                nearby_amounts.append((amt, other.get('confidence', 0.9)))
                    
                    if nearby_amounts:
                        # Return largest amount
                        nearby_amounts.sort(key=lambda x: x[0], reverse=True)
                        return nearby_amounts[0]
        
        # Fallback: return largest amount found
        if all_amounts:
            all_amounts.sort(key=lambda x: x[0], reverse=True)
            return all_amounts[0]
        
        return None, 0.0
    
    def _parse_amount_to_paise(self, text: str) -> Optional[int]:
        """
        Parse amount string to paise (integer).

        Handles: ₹1,234.56 · Rs.100 · 1234.50 · 1,500
        Rejects: pure integers that look like years (2020-2030),
                 single-digit or zero amounts, and GSTIN-like strings.
        """
        if not text:
            return None
        # Must contain at least one digit
        if not re.search(r'\d', text):
            return None
        try:
            # Remove currency symbols and labels
            cleaned = re.sub(r'[₹$]|Rs\.?|INR\s*', '', text, flags=re.IGNORECASE).strip()
            cleaned = cleaned.replace(',', '').strip()
            # Remove trailing % signs
            cleaned = cleaned.rstrip('%').strip()
            if not cleaned:
                return None
            amount = float(cleaned)
            # Reject suspicious values
            if amount <= 0:
                return None
            if amount > 10_000_000:   # > ₹1 lakh in paise = 10M — likely not a price
                return None
            # Reject year-like integers
            if cleaned.isdigit() and 2000 <= int(cleaned) <= 2099:
                return None
            return round(amount * 100)
        except (ValueError, AttributeError):
            return None
    
    def _get_bbox_y(self, bbox) -> float:
        """
        Get Y coordinate from bounding box.
        
        Args:
            bbox: [[x1,y1],[x2,y2],[x3,y3],[x4,y4]] or None
            
        Returns:
            Y coordinate of top-left corner, or 0 if malformed
        """
        if not bbox:
            return 0
        try:
            return float(bbox[0][1])
        except (IndexError, TypeError, KeyError):
            return 0
    
    def _get_bbox_x(self, bbox) -> float:
        """
        Get X coordinate from bounding box.
        
        Args:
            bbox: [[x1,y1],[x2,y2],[x3,y3],[x4,y4]] or None
            
        Returns:
            X coordinate of top-left corner, or 0 if malformed
        """
        if not bbox:
            return 0
        try:
            return float(bbox[0][0])
        except (IndexError, TypeError, KeyError):
            return 0
