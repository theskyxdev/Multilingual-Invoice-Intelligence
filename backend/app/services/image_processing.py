"""
Image pre-processing pipeline for Stage 2.

This module provides functions for loading, deskewing, cropping, denoising,
and sharpening invoice images before OCR processing.

All functions accept and return numpy arrays for testability and pipeline composition.
"""
import json
import os
from pathlib import Path
from typing import Dict, List, Optional

import cv2
import numpy as np
from PIL import Image, ImageOps


def load_image(path: str) -> np.ndarray:
    """
    Load an image from the given path and correct for EXIF rotation.
    
    Args:
        path: Path to the image file.
        
    Returns:
        NumPy array (BGR format for OpenCV compatibility).
    """
    # Open with PIL to handle EXIF orientation
    pil_image = Image.open(path)
    
    # Apply EXIF orientation correction
    pil_image = ImageOps.exif_transpose(pil_image)
    
    # Convert to numpy array (RGB)
    rgb_array = np.array(pil_image)
    
    # Convert RGB to BGR for OpenCV
    if len(rgb_array.shape) == 3 and rgb_array.shape[2] == 3:
        bgr_array = cv2.cvtColor(rgb_array, cv2.COLOR_RGB2BGR)
    else:
        # Grayscale - convert to BGR for consistent processing
        bgr_array = cv2.cvtColor(rgb_array, cv2.COLOR_GRAY2BGR)
    
    return bgr_array


def deskew(image: np.ndarray) -> np.ndarray:
    """
    Detect and correct document skew using contour analysis.
    
    Args:
        image: Input image as numpy array (BGR format).
        
    Returns:
        Deskewed image as numpy array.
    """
    # Convert to grayscale
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()
    
    # Threshold to get binary image
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    # Find contours
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    if not contours:
        return image
    
    # Find largest contour
    largest_contour = max(contours, key=cv2.contourArea)
    area = cv2.contourArea(largest_contour)
    
    # Skip small contours (likely noise)
    if area < 1000:
        return image
    
    # Get minimum area rectangle
    rect = cv2.minAreaRect(largest_contour)
    angle = rect[-1]
    
    # Normalize angle
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
    
    # Skip if angle is negligible
    if abs(angle) < 0.5:
        return image
    
    # Get image center
    h, w = gray.shape
    center = (w // 2, h // 2)
    
    # Get rotation matrix
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    
    # Rotate image
    rotated = cv2.warpAffine(
        image,
        matrix,
        (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE
    )
    
    return rotated


def crop_document(image: np.ndarray) -> np.ndarray:
    """
    Lightly crop to remove large blank borders only.

    Uses a conservative approach: finds the bounding box of all non-white
    content and adds a generous margin. If the crop would remove more than
    20% of the image in any dimension, the original is returned unchanged.
    This prevents the previous aggressive quadrilateral transform from
    destroying synthetic or photo bills.

    Args:
        image: Input image as numpy array (BGR format).

    Returns:
        Cropped image (or original if crop is unsafe).
    """
    h, w = image.shape[:2]

    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image.copy()

    # Threshold: anything darker than 240 is "content"
    _, thresh = cv2.threshold(gray, 240, 255, cv2.THRESH_BINARY_INV)

    # Find non-zero (content) pixels
    coords = cv2.findNonZero(thresh)
    if coords is None:
        return image

    x, y, cw, ch = cv2.boundingRect(coords)

    # Safety check: don't crop if content fills <50% of image (likely failed detection)
    if cw < w * 0.4 or ch < h * 0.4:
        return image

    # Add a 2% margin
    margin_x = max(10, int(w * 0.02))
    margin_y = max(10, int(h * 0.02))
    x1 = max(0, x - margin_x)
    y1 = max(0, y - margin_y)
    x2 = min(w, x + cw + margin_x)
    y2 = min(h, y + ch + margin_y)

    # Only crop if we're removing less than 15% from each side
    if (x1 / w > 0.15) or (y1 / h > 0.15) or ((w - x2) / w > 0.15) or ((h - y2) / h > 0.15):
        return image

    return image[y1:y2, x1:x2]


def denoise(image: np.ndarray) -> np.ndarray:
    """
    Remove noise from the image using Non-Local Means Denoising.
    
    Args:
        image: Input image as numpy array (BGR or grayscale).
        
    Returns:
        Denoised image.
    """
    # Ensure BGR format for the function
    if len(image.shape) == 2:
        # Grayscale - convert to BGR for processing
        bgr_image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    else:
        bgr_image = image.copy()
    
    # Apply fastNlMeansDenoisingColored
    # h = 10 (filter strength), templateWindowSize = 7, searchWindowSize = 21
    denoised = cv2.fastNlMeansDenoisingColored(
        bgr_image,
        None,
        h=10,
        hColor=10,
        templateWindowSize=7,
        searchWindowSize=21
    )
    
    return denoised


def sharpen(image: np.ndarray) -> np.ndarray:
    """
    Sharpen the image using unsharp masking.
    
    Args:
        image: Input image as numpy array (BGR format).
        
    Returns:
        Sharpened image.
    """
    # Convert to grayscale for sharpening calculation
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()
    
    # Create Gaussian blurred version
    blurred = cv2.GaussianBlur(gray, (0, 0), 2.0)
    
    # Calculate unsharp mask (original - blurred)
    unsharp_mask = cv2.addWeighted(gray, 1.0, blurred, -0.5, 0)
    
    # Add the unsharp mask to original (weighted additive)
    # This is equivalent to: sharpened = gray + 0.5 * unsharp_mask
    sharpened = cv2.addWeighted(gray, 1.0, unsharp_mask, 0.5, 0)
    
    # If original was BGR, convert result back to BGR
    if len(image.shape) == 3:
        sharpened = cv2.cvtColor(sharpened, cv2.COLOR_GRAY2BGR)
    
    return sharpened


def process_image(input_path: str, output_path: str) -> Dict:
    """
    Run the full image processing pipeline on the input image.
    
    Pipeline steps: deskew -> crop -> denoise -> sharpen
    
    Args:
        input_path: Path to the input image file.
        output_path: Path where the processed image will be saved.
        
    Returns:
        Dictionary with pipeline results:
        {
            "steps": ["deskew", "crop", "denoise", "sharpen"],
            "success": True
        }
    """
    # Ensure output directory exists
    output_dir = Path(output_path).parent
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Load image
    image = load_image(input_path)
    
    # Apply processing steps
    # 1. Deskew
    deskewed = deskew(image)
    
    # 2. Crop document
    cropped = crop_document(deskewed)
    
    # 3. Denoise
    denoised = denoise(cropped)
    
    # 4. Sharpen
    sharpened = sharpen(denoised)
    
    # Save processed image as JPEG
    # Convert BGR to RGB for saving
    if len(sharpened.shape) == 3:
        rgb_output = cv2.cvtColor(sharpened, cv2.COLOR_BGR2RGB)
    else:
        rgb_output = sharpened
    
    # Save using PIL for consistent JPEG output
    pil_image = Image.fromarray(rgb_output)
    pil_image.save(output_path, "JPEG", quality=95)
    
    return {
        "steps": ["deskew", "crop", "denoise", "sharpen"],
        "success": True
    }