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
    Detect document edges and crop to the detected document boundary.
    
    Uses Canny edge detection and finds the largest quadrilateral contour.
    Falls back to bounding rectangle if no quadrilateral is found.
    
    Args:
        image: Input image as numpy array (BGR format).
        
    Returns:
        Cropped image.
    """
    # Convert to grayscale
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()
    
    # Apply Gaussian blur to reduce noise
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    
    # Apply Canny edge detection
    edges = cv2.Canny(blurred, 50, 150)
    
    # Find contours
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    if not contours:
        return image
    
    # Sort contours by area (largest first)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)
    
    # Try to find a quadrilateral
    quadrilateral = None
    for contour in contours[:10]:  # Check top 10 contours
        area = cv2.contourArea(contour)
        if area < 5000:  # Skip small contours
            continue
        
        # Approximate the contour
        peri = cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, 0.02 * peri, True)
        
        if len(approx) == 4:
            quadrilateral = approx
            break
    
    h, w = image.shape[:2]
    
    if quadrilateral is not None:
        # Perspective transform
        pts = quadrilateral.reshape(4, 2).astype(np.float32)
        
        # Order points: top-left, top-right, bottom-right, bottom-left
        s = pts.sum(axis=1)
        top_left = pts[np.argmin(s)]
        bottom_right = pts[np.argmax(s)]
        
        diff = np.diff(pts, axis=1)
        top_right = pts[np.argmin(diff)]
        bottom_left = pts[np.argmax(diff)]
        
        ordered_pts = np.array([top_left, top_right, bottom_right, bottom_left], dtype=np.float32)
        
        # Calculate destination dimensions
        width_a = np.sqrt(((bottom_right[0] - bottom_left[0]) ** 2) + ((bottom_right[1] - bottom_left[1]) ** 2))
        width_b = np.sqrt(((top_right[0] - top_left[0]) ** 2) + ((top_right[1] - top_left[1]) ** 2))
        max_width = int(max(width_a, width_b))
        
        height_a = np.sqrt(((top_right[0] - bottom_right[0]) ** 2) + ((top_right[1] - bottom_right[1]) ** 2))
        height_b = np.sqrt(((top_left[0] - bottom_left[0]) ** 2) + ((top_left[1] - bottom_left[1]) ** 2))
        max_height = int(max(height_a, height_b))
        
        # Destination points
        dst = np.array([
            [0, 0],
            [max_width - 1, 0],
            [max_width - 1, max_height - 1],
            [0, max_height - 1]
        ], dtype=np.float32)
        
        # Get perspective transform
        matrix = cv2.getPerspectiveTransform(ordered_pts, dst)
        
        # Apply perspective transform
        cropped = cv2.warpPerspective(image, matrix, (max_width, max_height))
        
        return cropped
    else:
        # Fall back to bounding rectangle of largest contour
        largest = contours[0]
        x, y, cw, ch = cv2.boundingRect(largest)
        
        # Add small margin
        margin = 5
        x = max(0, x - margin)
        y = max(0, y - margin)
        cw = min(image.shape[1] - x, cw + 2 * margin)
        ch = min(image.shape[0] - y, ch + 2 * margin)
        
        return image[y:y+ch, x:x+cw]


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