"""
OCR endpoints for bill text extraction using PaddleOCR.
"""
import json
import os

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Bill
from ..schemas import OCRResponse
from ..services.ocr import run_ocr

router = APIRouter(prefix="/bills", tags=["ocr"])


@router.post("/{bill_id}/ocr", response_model=OCRResponse)
async def process_ocr(
    bill_id: int,
    db: Session = Depends(get_db)
):
    """
    Run OCR on a bill's image.
    
    Determines the image path (processed_image_path if available, else file_path).
    For PDFs, requires processed_image_path to exist.
    Sets bill status to 'ocr_processing', runs OCR, then updates bill with results.
    """
    # Get bill from database
    bill = db.query(Bill).filter(Bill.id == bill_id).first()
    
    if bill is None:
        raise HTTPException(status_code=404, detail="Bill not found")
    
    # Determine image path.
    # Prefer the ORIGINAL file — the processed image may be aggressively cropped.
    # We fall back to processed only if original is missing.
    image_path = None

    if bill.file_path and os.path.exists(bill.file_path) and bill.file_type != 'pdf':
        image_path = bill.file_path
    elif bill.processed_image_path and os.path.exists(bill.processed_image_path):
        image_path = bill.processed_image_path
    
    # Validate image file exists
    if image_path is None:
        raise HTTPException(
            status_code=400,
            detail="Image file not found on disk"
        )
    
    # For PDFs, require processed image
    if bill.file_type == 'pdf' and not bill.processed_image_path:
        raise HTTPException(
            status_code=400,
            detail="PDF bills require image extraction first"
        )
    
    # Set status to ocr_processing and commit
    bill.status = 'ocr_processing'
    db.commit()
    
    # Run OCR
    result = run_ocr(image_path)
    
    # Handle errors
    if result['error']:
        # Rollback to pending status
        bill.status = 'pending'
        db.commit()
        raise HTTPException(status_code=422, detail=result['error'])
    
    # Update bill with OCR results
    bill.raw_ocr_text = result['raw_text']
    bill.ocr_bounding_boxes = json.dumps(result['detections'])
    bill.ocr_language = result['language']
    bill.status = 'processed'
    db.commit()
    
    # Prepare response
    raw_text = result['raw_text'] or ''
    word_count = len(raw_text.split()) if raw_text else 0
    
    return OCRResponse(
        bill_id=bill.id,
        status=bill.status,
        language=result['language'],
        word_count=word_count,
        detection_count=len(result['detections']),
        duration_ms=result['duration_ms'],
        raw_text_preview=raw_text[:200] if raw_text else '',
        error=result['error']
    )