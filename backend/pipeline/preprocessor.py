"""
Image enhancement pipeline applied before sending to Claude Vision / Tesseract.
Operations: deskew (Hough transform), denoise, adaptive threshold.
Original files are never modified - a new enhanced copy is written next to it.
"""
import os
import math

import cv2
import numpy as np

from utils.logger import get_logger

log = get_logger(__name__)


def _deskew(gray: np.ndarray) -> np.ndarray:
    """Estimate skew angle via Hough line transform and rotate to correct it."""
    try:
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)
        lines = cv2.HoughLinesP(
            edges, 1, np.pi / 180, threshold=150, minLineLength=100, maxLineGap=10
        )
        if lines is None or len(lines) == 0:
            return gray

        angles = []
        for line in lines:
            x1, y1, x2, y2 = line[0]
            if x2 - x1 == 0:
                continue
            angle = math.degrees(math.atan2(y2 - y1, x2 - x1))
            # Only consider near-horizontal lines (typical for document text/tables)
            if -45 < angle < 45:
                angles.append(angle)

        if not angles:
            return gray

        median_angle = float(np.median(angles))
        if abs(median_angle) < 0.3:
            return gray  # not worth rotating

        h, w = gray.shape
        center = (w // 2, h // 2)
        rot_matrix = cv2.getRotationMatrix2D(center, median_angle, 1.0)
        rotated = cv2.warpAffine(
            gray, rot_matrix, (w, h),
            flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
        )
        return rotated
    except Exception as e:
        log.warning(f"Deskew failed, returning original: {e}")
        return gray


def _denoise(gray: np.ndarray) -> np.ndarray:
    return cv2.fastNlMeansDenoising(gray, h=10)


def _adaptive_threshold(gray: np.ndarray) -> np.ndarray:
    return cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 10
    )


def enhance_image(image_path: str, out_path: str = None,
                   apply_threshold: bool = False) -> str:
    """
    Enhance an image for OCR/clarity: deskew + denoise (+ optional binarize).
    Returns the path to the enhanced image. `apply_threshold` is kept False
    by default because Claude Vision performs better on grayscale/colour
    images than on pure black & white binarized ones; it's mainly useful
    for the Tesseract fallback path.
    """
    img = cv2.imread(image_path)
    if img is None:
        log.warning(f"Could not read image for enhancement: {image_path}")
        return image_path

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = _deskew(gray)
    gray = _denoise(gray)

    if apply_threshold:
        result = _adaptive_threshold(gray)
    else:
        # keep it as enhanced grayscale (better for vision models than pure B/W)
        result = gray

    if out_path is None:
        base, ext = os.path.splitext(image_path)
        out_path = f"{base}_enhanced{ext or '.png'}"

    cv2.imwrite(out_path, result)
    return out_path
