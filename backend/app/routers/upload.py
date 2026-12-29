"""
Upload endpoint for bill images and PDFs.

Accepts JPEG, PNG, and PDF files up to 10 MB.
Performs duplicate detection based on file size and hash.
Applies image processing pipeline to JPEG and PNG files.
"""
import hashlib
import io
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Bill
from ..schemas import BillUploadResponse
from ..services.image_processing import process_image

router = APIRouter(prefix="/bills", tags=["bills"])

# Maximum file size: 10 MB
MAX_FILE_SIZE = settings.MAX_FILE_SIZE_BYTES

# Allowed MIME types
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "application/pdf"}


def compute_file_hash(file_bytes: bytes) -> str:
    """
    Compute SHA256 hash of file content.
    
    Args:
        file_bytes: File content as bytes.
        
    Returns:
        Hex string of SHA256 hash.
    """
    return hashlib.sha256(file_bytes).hexdigest()


def get_file_extension(mime_type: str) -> str:
    """Get file extension from MIME type."""
    extension_map = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "application/pdf": ".pdf"
    }
    return extension_map.get(mime_type, ".bin")


def is_processable_image(mime_type: str) -> bool:
    """Check if the file type can be processed by the image pipeline."""
    return mime_type in {"image/jpeg", "image/png"}


def check_duplicate(db: Session, file_size: int, file_hash: str) -> Optional[int]:
    """
    Check if a bill with the same size and hash already exists.
    
    Args:
        db: Database session.
        file_size: Size of the uploaded file in bytes.
        file_hash: SHA256 hash of the file content.
        
    Returns:
        ID of existing bill if found, None otherwise.
    """
    existing = db.query(Bill).filter(
        Bill.file_size_bytes == file_size,
        Bill.file_hash == file_hash
    ).first()
    
    return existing.id if existing else None


def get_upload_dirs() -> tuple:
    """Get upload and processed directories, creating them if needed."""
    # Resolve paths relative to backend directory
    backend_dir = Path(__file__).resolve().parent.parent.parent
    upload_dir = backend_dir / settings.UPLOAD_DIR
    processed_dir = upload_dir / "processed"
    
    upload_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    
    return upload_dir, processed_dir


@router.post("/upload", response_model=BillUploadResponse)
async def upload_bill(
    file: UploadFile = File(..., alias="file"),
    db: Session = Depends(get_db)
):
    """
    Upload a bill image or PDF.
    
    Accepts JPEG, PNG, or PDF files up to 10 MB.
    - JPEG and PNG files are processed through the image pipeline
    - PDF files are stored as-is
    - Duplicate files are warned but not blocked
    
    Returns bill ID, filename, status, timestamp, and processed image path (if applicable).
    """
    # Validate MIME type
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Allowed: JPEG, PNG, PDF"
        )
    
    # Read file content into memory
    content = await file.read()
    file_size = len(content)
    
    # Validate file size
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File too large. Maximum size is 10 MB"
        )
    
    # Compute file hash for duplicate detection
    file_hash = compute_file_hash(content)
    
    # Get unique filename
    file_ext = get_file_extension(file.content_type)
    file_uuid = str(uuid.uuid4())
    filename = f"{file_uuid}{file_ext}"
    
    # Get upload directories
    upload_dir, processed_dir = get_upload_dirs()
    
    # Save original file
    original_path = upload_dir / filename
    with open(original_path, "wb") as f:
        f.write(content)
    
    # Determine file type
    file_type = "image" if file.content_type.startswith("image/") else "pdf"
    
    # Check for duplicates
    existing_bill_id = check_duplicate(db, file_size, file_hash)
    duplicate_warning = existing_bill_id is not None
    
    # Process image if applicable
    processed_image_path: Optional[str] = None
    processing_applied: Optional[str] = None
    
    if is_processable_image(file.content_type):
        processed_filename = f"{file_uuid}_processed.jpg"
        processed_path = processed_dir / processed_filename
        
        try:
            result = process_image(str(original_path), str(processed_path))
            processing_applied = json.dumps(result)
            processed_image_path = str(processed_path)
        except Exception as e:
            # Log error but don't fail the upload
            # Image processing is best-effort
            processing_applied = json.dumps({"steps": [], "success": False, "error": str(e)})
    
    # Create bill record
    bill = Bill(
        filename=file.filename or filename,
        file_path=str(original_path),
        file_type=file_type,
        file_size_bytes=file_size,
        file_hash=file_hash,
        status="pending",
        processed_image_path=processed_image_path,
        processing_applied=processing_applied
    )
    
    db.add(bill)
    db.commit()
    db.refresh(bill)
    
    return BillUploadResponse(
        bill_id=bill.id,
        filename=bill.filename,
        status=bill.status,
        upload_timestamp=bill.uploaded_at,
        processed_image_path=processed_image_path,
        duplicate_warning=duplicate_warning,
        existing_bill_id=existing_bill_id
    )