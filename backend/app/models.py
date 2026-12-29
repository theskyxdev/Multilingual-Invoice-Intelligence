"""
SQLAlchemy ORM models for Invoice Intelligence.

All monetary fields use INTEGER paise (100 paise = ₹1) to avoid floating-point errors.
Every user-editable field stores the original OCR value (_original suffix) and the 
current working value.
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship, DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


class Bill(Base):
    """
    Represents a uploaded bill/invoice image or PDF.
    """
    __tablename__ = "bills"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)  # Original file path
    file_type = Column(String(10))  # 'image' or 'pdf'
    file_size_bytes = Column(Integer)
    file_hash = Column(String(64), nullable=True)  # SHA256 hash of file content
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String(20), default='pending')  # 'pending', 'processed', 'reviewed'
    ocr_language = Column(String(5))  # 'en', 'hi', 'mr'
    raw_ocr_text = Column(Text, nullable=True)
    ocr_bounding_boxes = Column(Text, nullable=True)  # JSON string of [{text, bbox, confidence}]
    
    # Image processing fields
    processed_image_path = Column(String(500), nullable=True)  # Path to processed image
    processing_applied = Column(Text, nullable=True)  # JSON string of applied processing steps
    
    # Relationships
    invoices = relationship('Invoice', back_populates='bill', cascade='all, delete-orphan')


class Invoice(Base):
    """
    Represents extracted invoice data from a bill.
    Stores both original OCR values and user-corrected values.
    """
    __tablename__ = "invoices"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    bill_id = Column(Integer, ForeignKey('bills.id'), nullable=False)
    
    # Shop information
    shop_name = Column(String(255), nullable=True)
    shop_name_original = Column(String(255), nullable=True)
    gstin = Column(String(15), nullable=True)
    gstin_original = Column(String(15), nullable=True)
    
    # Invoice details
    invoice_number = Column(String(100), nullable=True)
    invoice_number_original = Column(String(100), nullable=True)
    invoice_date = Column(String(50), nullable=True)  # stored as string to preserve original format
    invoice_date_original = Column(String(50), nullable=True)
    
    # Monetary values in Paise (INTEGER)
    subtotal_paise = Column(Integer, nullable=True)
    subtotal_paise_original = Column(Integer, nullable=True)
    cgst_paise = Column(Integer, nullable=True)
    cgst_paise_original = Column(Integer, nullable=True)
    sgst_paise = Column(Integer, nullable=True)
    sgst_paise_original = Column(Integer, nullable=True)
    igst_paise = Column(Integer, nullable=True)
    igst_paise_original = Column(Integer, nullable=True)
    total_paise = Column(Integer, nullable=True)
    total_paise_original = Column(Integer, nullable=True)
    
    # Validation and tracking
    is_duplicate = Column(Boolean, default=False)
    validation_flags = Column(Text, nullable=True)  # JSON array of flag strings
    confidence_scores = Column(Text, nullable=True)  # JSON object {field: score}
    corrected_by_user = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    bill = relationship('Bill', back_populates='invoices')
    line_items = relationship('LineItem', back_populates='invoice', cascade='all, delete-orphan')
    corrections = relationship('Correction', back_populates='invoice', cascade='all, delete-orphan')


class LineItem(Base):
    """
    Represents individual line items in an invoice.
    Uses bbox for table position detection from OCR.
    """
    __tablename__ = "line_items"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_id = Column(Integer, ForeignKey('invoices.id'), nullable=False)
    line_number = Column(Integer, nullable=False)
    
    # Item details
    description = Column(String(500), nullable=True)
    description_original = Column(String(500), nullable=True)
    quantity = Column(Float, nullable=True)  # can be fractional (2.5 kg)
    quantity_original = Column(Float, nullable=True)
    unit = Column(String(50), nullable=True)  # 'kg', 'pcs', 'L', etc.
    unit_original = Column(String(50), nullable=True)
    
    # Monetary values in Paise (INTEGER)
    rate_paise = Column(Integer, nullable=True)  # price per unit in paise
    rate_paise_original = Column(Integer, nullable=True)
    amount_paise = Column(Integer, nullable=True)  # quantity × rate in paise
    amount_paise_original = Column(Integer, nullable=True)
    
    # OCR metadata
    bbox = Column(Text, nullable=True)  # JSON {x, y, width, height} from OCR
    confidence = Column(Float, nullable=True)  # OCR confidence 0.0-1.0
    
    # Relationships
    invoice = relationship('Invoice', back_populates='line_items')


class Correction(Base):
    """
    Tracks all user corrections to invoice fields.
    Allows measuring OCR accuracy by comparing original vs corrected values.
    """
    __tablename__ = "corrections"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_id = Column(Integer, ForeignKey('invoices.id'), nullable=False)
    field_name = Column(String(100), nullable=False)  # e.g. 'shop_name', 'total_paise'
    original_value = Column(Text, nullable=True)
    corrected_value = Column(Text, nullable=True)
    corrected_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    invoice = relationship('Invoice', back_populates='corrections')