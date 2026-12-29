"""
Bill management API endpoints.

Provides CRUD operations for bills and their associated invoices,
line items, and corrections.
"""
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
)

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