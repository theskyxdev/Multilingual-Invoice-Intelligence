"""
Bill management API endpoints.

Provides CRUD operations for bills and their associated invoices,
line items, and corrections.
"""
import json
import os
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Bill, Invoice, Correction
from ..schemas import (
    BillResponse,
    BillListResponse,
    BillUpdate,
    CorrectionCreate,
    CorrectionResponse,
    ExtractionResponse,
    ExtractionFieldDetail,
)
from ..services.extraction import RuleBasedExtractor
from ..services.invoice_service import create_invoice_from_extraction

router = APIRouter(prefix="/bills", tags=["bills"])


def get_bill_or_404(bill_id: int, db: Session) -> Bill:
    """Get bill by ID or raise 404."""
    bill = db.query(Bill).filter(Bill.id == bill_id).first()
    if not bill:
        raise HTTPException(status_code=404, detail=f"Bill {bill_id} not found")
    return bill


@router.get("", response_model=List[BillListResponse])
def list_bills(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    List all uploaded bills with pagination.
    Returns basic info without nested invoice data.
    """
    bills = db.query(Bill).order_by(Bill.uploaded_at.desc()).offset(skip).limit(limit).all()
    
    # Build response with invoice count
    result = []
    for bill in bills:
        invoice_count = db.query(Invoice).filter(Invoice.bill_id == bill.id).count()
        result.append(BillListResponse(
            id=bill.id,
            filename=bill.filename,
            file_type=bill.file_type,
            status=bill.status,
            ocr_language=bill.ocr_language,
            uploaded_at=bill.uploaded_at,
            invoice_count=invoice_count
        ))
    
    return result


@router.get("/{bill_id}", response_model=BillResponse)
def get_bill(bill_id: int, db: Session = Depends(get_db)):
    """
    Get a single bill by ID with all nested data.
    Returns the bill along with its invoices, line items, and corrections.
    """
    bill = db.query(Bill).filter(Bill.id == bill_id).first()
    if not bill:
        raise HTTPException(status_code=404, detail=f"Bill {bill_id} not found")
    
    return bill


@router.get("/{bill_id}/preview")
def preview_bill(bill_id: int, db: Session = Depends(get_db)):
    """
    Get the processed image for preview.
    
    Returns the processed image if available, otherwise the original image.
    Returns 404 if no image is available.
    """
    bill = get_bill_or_404(bill_id, db)
    
    # Try processed image first
    if bill.processed_image_path and os.path.exists(bill.processed_image_path):
        return FileResponse(
            bill.processed_image_path,
            media_type="image/jpeg"
        )
    
    # Fall back to original if it's an image
    if bill.file_type == "image" and bill.file_path and os.path.exists(bill.file_path):
        # Determine media type from file extension
        ext = Path(bill.file_path).suffix.lower()
        media_type = "image/jpeg" if ext in {".jpg", ".jpeg"} else "image/png"
        return FileResponse(bill.file_path, media_type=media_type)
    
    # No image available
    raise HTTPException(
        status_code=404,
        detail="No image available for preview"
    )


@router.get("/{bill_id}/download")
def download_bill(bill_id: int, db: Session = Depends(get_db)):
    """
    Download the original uploaded file.
    
    Returns the original file with appropriate Content-Disposition header.
    """
    bill = get_bill_or_404(bill_id, db)
    
    if not bill.file_path or not os.path.exists(bill.file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    # Determine media type
    if bill.file_type == "pdf":
        media_type = "application/pdf"
    else:
        ext = Path(bill.file_path).suffix.lower()
        media_type = "image/jpeg" if ext in {".jpg", ".jpeg"} else "image/png"
    
    return FileResponse(
        bill.file_path,
        media_type=media_type,
        filename=bill.filename
    )


@router.patch("/{bill_id}", response_model=BillResponse)
def update_bill(
    bill_id: int,
    bill_update: BillUpdate,
    db: Session = Depends(get_db)
):
    """
    Update bill status or OCR language.
    Uses PATCH - only provided fields are updated.
    """
    bill = db.query(Bill).filter(Bill.id == bill_id).first()
    if not bill:
        raise HTTPException(status_code=404, detail=f"Bill {bill_id} not found")
    
    # Update only provided fields
    if bill_update.status is not None:
        bill.status = bill_update.status
    if bill_update.ocr_language is not None:
        bill.ocr_language = bill_update.ocr_language
    
    db.commit()
    db.refresh(bill)
    return bill


@router.delete("/{bill_id}")
def delete_bill(bill_id: int, db: Session = Depends(get_db)):
    """
    Delete a bill and all associated data.
    Cascade deletes invoices, line items, and corrections via ORM relationships.
    """
    bill = db.query(Bill).filter(Bill.id == bill_id).first()
    if not bill:
        raise HTTPException(status_code=404, detail=f"Bill {bill_id} not found")
    
    db.delete(bill)  # Cascade deletes related invoices, line_items, corrections
    db.commit()
    
    return {"message": f"Bill {bill_id} deleted successfully"}


@router.post("/{bill_id}/corrections", response_model=CorrectionResponse)
def create_correction(
    bill_id: int,
    correction: CorrectionCreate,
    db: Session = Depends(get_db)
):
    """
    Create a correction record for an invoice.
    Also updates the corresponding field on the invoice and marks it as user-corrected.
    """
    # Get the bill
    bill = db.query(Bill).filter(Bill.id == bill_id).first()
    if not bill:
        raise HTTPException(status_code=404, detail=f"Bill {bill_id} not found")
    
    # Get the associated invoice
    invoice = db.query(Invoice).filter(Invoice.bill_id == bill_id).first()
    if not invoice:
        raise HTTPException(status_code=400, detail="Bill has no invoice yet")
    
    # Create correction record
    new_correction = Correction(
        invoice_id=invoice.id,
        field_name=correction.field_name,
        original_value=correction.original_value,
        corrected_value=correction.corrected_value
    )
    db.add(new_correction)
    
    # Update the corresponding field on the invoice
    field_map = {
        'shop_name': 'shop_name',
        'gstin': 'gstin',
        'invoice_number': 'invoice_number',
        'invoice_date': 'invoice_date',
        'subtotal_paise': 'subtotal_paise',
        'cgst_paise': 'cgst_paise',
        'sgst_paise': 'sgst_paise',
        'igst_paise': 'igst_paise',
        'total_paise': 'total_paise',
    }
    
    if correction.field_name in field_map:
        setattr(invoice, correction.field_name, correction.corrected_value)
        invoice.corrected_by_user = True
    
    db.commit()
    db.refresh(new_correction)
    
    return new_correction


@router.post("/{bill_id}/extract", response_model=ExtractionResponse)
def extract_invoice(bill_id: int, db: Session = Depends(get_db)):
    """
    Extract invoice data from OCR results.
    
    Runs rule-based extraction on the bill's OCR data and creates
    an Invoice record with line items.
    
    Returns 400 if OCR has not been run on the bill.
    """
    bill = get_bill_or_404(bill_id, db)
    
    # Check if OCR has been run
    if bill.raw_ocr_text is None and bill.ocr_bounding_boxes is None:
        raise HTTPException(
            status_code=400,
            detail="OCR has not been run on this bill. Run POST /bills/{id}/ocr first."
        )
    
    try:
        # Parse detections
        detections = json.loads(bill.ocr_bounding_boxes) if bill.ocr_bounding_boxes else []
        
        # Build OCR result
        ocr_result = {
            'raw_text': bill.raw_ocr_text or '',
            'detections': detections
        }
        
        # Run extraction
        extractor = RuleBasedExtractor()
        extraction_result = extractor.extract(ocr_result)
        
        # Create invoice in database
        invoice = create_invoice_from_extraction(bill_id, extraction_result, db)
        
        # Update bill status
        bill.status = 'extracted'
        db.commit()
        
        # Build confidence thresholds for low-confidence fields
        low_confidence_fields = []
        confidence_scores = extraction_result.get('confidence_scores', {})
        threshold = 0.75
        
        for field, score in confidence_scores.items():
            if score < threshold:
                low_confidence_fields.append(field)
        
        # Build response
        def build_field_detail(field_name: str) -> ExtractionFieldDetail:
            value = extraction_result.get(field_name)
            original = extraction_result.get(f'{field_name}_original')
            conf = confidence_scores.get(field_name)
            return ExtractionFieldDetail(
                value=str(value) if value is not None else None,
                original_value=str(original) if original is not None else None,
                confidence=conf,
                low_confidence=conf is not None and conf < threshold
            )
        
        return ExtractionResponse(
            bill_id=bill_id,
            invoice_id=invoice.id,
            status='extracted',
            shop_name=build_field_detail('shop_name') if extraction_result.get('shop_name') else None,
            gstin=build_field_detail('gstin') if extraction_result.get('gstin') else None,
            invoice_number=build_field_detail('invoice_number') if extraction_result.get('invoice_number') else None,
            invoice_date=build_field_detail('invoice_date') if extraction_result.get('invoice_date') else None,
            total_paise=extraction_result.get('total_paise'),
            cgst_paise=extraction_result.get('cgst_paise'),
            sgst_paise=extraction_result.get('sgst_paise'),
            igst_paise=extraction_result.get('igst_paise'),
            line_item_count=len(extraction_result.get('line_items', [])),
            low_confidence_fields=low_confidence_fields,
            validation_flags=extraction_result.get('validation_flags', []),
            error=None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))