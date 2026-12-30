"""
Invoice service for persisting extracted invoice data.
"""
import json
from typing import Dict, Any

from sqlalchemy.orm import Session

from ..models import Invoice, LineItem


def create_invoice_from_extraction(bill_id: int, extraction_result: dict, db: Session) -> Invoice:
    """
    Create an Invoice record from extraction result.
    
    Args:
        bill_id: ID of the bill this invoice belongs to
        extraction_result: Dict with extracted fields from RuleBasedExtractor
        db: Database session
        
    Returns:
        Created Invoice instance
    """
    # Create Invoice record
    invoice = Invoice(
        bill_id=bill_id,
        shop_name=extraction_result.get('shop_name'),
        shop_name_original=extraction_result.get('shop_name_original'),
        gstin=extraction_result.get('gstin'),
        gstin_original=extraction_result.get('gstin_original'),
        invoice_number=extraction_result.get('invoice_number'),
        invoice_number_original=extraction_result.get('invoice_number_original'),
        invoice_date=extraction_result.get('invoice_date'),
        invoice_date_original=extraction_result.get('invoice_date_original'),
        subtotal_paise=extraction_result.get('subtotal_paise'),
        subtotal_paise_original=extraction_result.get('subtotal_paise_original'),
        cgst_paise=extraction_result.get('cgst_paise'),
        cgst_paise_original=extraction_result.get('cgst_paise_original'),
        sgst_paise=extraction_result.get('sgst_paise'),
        sgst_paise_original=extraction_result.get('sgst_paise_original'),
        igst_paise=extraction_result.get('igst_paise'),
        igst_paise_original=extraction_result.get('igst_paise_original'),
        total_paise=extraction_result.get('total_paise'),
        total_paise_original=extraction_result.get('total_paise_original'),
        confidence_scores=json.dumps(extraction_result.get('confidence_scores', {})),
        validation_flags=json.dumps(extraction_result.get('validation_flags', [])),
    )
    
    db.add(invoice)
    db.flush()  # Get invoice.id
    
    # Create LineItem records
    for idx, item in enumerate(extraction_result.get('line_items', [])):
        line_item = LineItem(
            invoice_id=invoice.id,
            line_number=idx + 1,
            description=item.get('description'),
            description_original=item.get('description_original'),
            quantity=item.get('quantity'),
            quantity_original=item.get('quantity'),  # Same as quantity since no correction yet
            unit=item.get('unit'),
            unit_original=item.get('unit'),  # Same as unit since no correction yet
            rate_paise=item.get('rate_paise'),
            rate_paise_original=item.get('rate_paise_original'),
            amount_paise=item.get('amount_paise'),
            amount_paise_original=item.get('amount_paise_original'),
            bbox=item.get('bbox'),
            confidence=item.get('confidence'),
        )
        db.add(line_item)
    
    db.commit()
    db.refresh(invoice)
    
    return invoice
