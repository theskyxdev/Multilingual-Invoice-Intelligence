"""
Pydantic schemas for Invoice Intelligence API.

Naming convention: Fields ending in _paise are INTEGER paise values (₹1 = 100 paise).
All monetary values use paise to avoid floating-point precision issues.
"""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict


# ============================================================
# Correction Schemas
# ============================================================

class CorrectionBase(BaseModel):
    """Base schema for correction data."""
    field_name: str
    original_value: Optional[str] = None
    corrected_value: Optional[str] = None


class CorrectionCreate(CorrectionBase):
    """Schema for creating a new correction."""
    pass


class CorrectionResponse(CorrectionBase):
    """Schema for correction response."""
    id: int
    invoice_id: int
    corrected_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ============================================================
# LineItem Schemas
# ============================================================

class LineItemBase(BaseModel):
    """Base schema for line item data."""
    line_number: int
    description: Optional[str] = None
    description_original: Optional[str] = None
    quantity: Optional[float] = None
    quantity_original: Optional[float] = None
    unit: Optional[str] = None
    unit_original: Optional[str] = None
    rate_paise: Optional[int] = None
    rate_paise_original: Optional[int] = None
    amount_paise: Optional[int] = None
    amount_paise_original: Optional[int] = None
    bbox: Optional[str] = None
    confidence: Optional[float] = None


class LineItemCreate(LineItemBase):
    """Schema for creating a new line item."""
    invoice_id: int


class LineItemResponse(LineItemBase):
    """Schema for line item response."""
    id: int
    invoice_id: int
    
    model_config = ConfigDict(from_attributes=True)


# ============================================================
# Invoice Schemas
# ============================================================

class InvoiceBase(BaseModel):
    """Base schema for invoice data."""
    shop_name: Optional[str] = None
    shop_name_original: Optional[str] = None
    gstin: Optional[str] = None
    gstin_original: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_number_original: Optional[str] = None
    invoice_date: Optional[str] = None
    invoice_date_original: Optional[str] = None
    subtotal_paise: Optional[int] = None
    subtotal_paise_original: Optional[int] = None
    cgst_paise: Optional[int] = None
    cgst_paise_original: Optional[int] = None
    sgst_paise: Optional[int] = None
    sgst_paise_original: Optional[int] = None
    igst_paise: Optional[int] = None
    igst_paise_original: Optional[int] = None
    total_paise: Optional[int] = None
    total_paise_original: Optional[int] = None
    is_duplicate: bool = False
    validation_flags: Optional[str] = None
    confidence_scores: Optional[str] = None
    corrected_by_user: bool = False


class InvoiceCreate(InvoiceBase):
    """Schema for creating a new invoice."""
    bill_id: int


class InvoiceResponse(InvoiceBase):
    """Schema for invoice response with nested data."""
    id: int
    bill_id: int
    created_at: datetime
    line_items: List[LineItemResponse] = []
    corrections: List[CorrectionResponse] = []
    
    model_config = ConfigDict(from_attributes=True)


# ============================================================
# Bill Schemas
# ============================================================

class BillBase(BaseModel):
    """Base schema for bill data."""
    filename: str
    file_path: str
    file_type: Optional[str] = None
    file_size_bytes: Optional[int] = None
    status: str = 'pending'
    ocr_language: Optional[str] = None


class BillCreate(BillBase):
    """Schema for creating a new bill."""
    pass


class BillResponse(BillBase):
    """Schema for bill response with nested invoices."""
    id: int
    uploaded_at: datetime
    raw_ocr_text: Optional[str] = None
    ocr_bounding_boxes: Optional[str] = None
    invoices: List[InvoiceResponse] = []
    
    model_config = ConfigDict(from_attributes=True)


class BillListResponse(BaseModel):
    """Schema for bill list endpoint (without nested invoices)."""
    id: int
    filename: str
    file_type: Optional[str]
    status: str
    ocr_language: Optional[str]
    uploaded_at: datetime
    invoice_count: int = 0
    
    model_config = ConfigDict(from_attributes=True)


class BillUpdate(BaseModel):
    """Schema for updating bill fields (used in PATCH)."""
    status: Optional[str] = None
    ocr_language: Optional[str] = None


class BillUploadResponse(BaseModel):
    """Schema for upload endpoint response."""
    bill_id: int
    filename: str
    status: str
    upload_timestamp: datetime
    processed_image_path: Optional[str] = None
    duplicate_warning: bool = False
    existing_bill_id: Optional[int] = None
    
    model_config = ConfigDict(from_attributes=True)


# ============================================================
# OCR Schemas
# ============================================================

class OCRResponse(BaseModel):
    """Schema for OCR endpoint response."""
    bill_id: int
    status: str
    language: str
    word_count: int
    detection_count: int
    duration_ms: float
    raw_text_preview: str  # first 200 chars of raw_text
    error: Optional[str] = None


# ============================================================
# Extraction Schemas
# ============================================================

class ExtractionFieldDetail(BaseModel):
    """Schema for individual extraction field details."""
    value: Optional[str] = None
    original_value: Optional[str] = None
    confidence: Optional[float] = None
    low_confidence: bool = False


class ExtractionResponse(BaseModel):
    """Schema for extraction endpoint response."""
    bill_id: int
    invoice_id: int
    status: str
    shop_name: Optional[ExtractionFieldDetail] = None
    gstin: Optional[ExtractionFieldDetail] = None
    invoice_number: Optional[ExtractionFieldDetail] = None
    invoice_date: Optional[ExtractionFieldDetail] = None
    total_paise: Optional[int] = None
    cgst_paise: Optional[int] = None
    sgst_paise: Optional[int] = None
    igst_paise: Optional[int] = None
    line_item_count: int = 0
    low_confidence_fields: List[str] = []
    validation_flags: List[str] = []
    error: Optional[str] = None