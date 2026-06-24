"""
Task 1 - Document Clarity Check.
Uses the Laplacian variance method to detect blur. Works on images directly;
for PDFs, the first page is rendered to an image first.
"""
import os

import cv2
import numpy as np

from config import Config
from utils.file_utils import is_pdf
from utils.logger import get_logger
from pipeline.pdf_handler import pdf_first_page_to_image, cleanup_temp_dir

log = get_logger(__name__)

# Empirically, Laplacian variance for sharp document scans tends to range
# roughly 0-2000+. We normalize into a 0-100 "clarity score" using a cap.
VARIANCE_CAP = 1500.0


def _laplacian_variance(gray: np.ndarray) -> float:
    lap = cv2.Laplacian(gray, cv2.CV_64F)
    return float(lap.var())


def _variance_to_score(variance: float) -> int:
    score = (variance / VARIANCE_CAP) * 100.0
    score = max(0.0, min(100.0, score))
    return int(round(score))


def check_image_clarity(image_path: str) -> dict:
    img = cv2.imread(image_path)
    if img is None:
        return {
            "score": 0,
            "status": "BLUR",
            "is_readable": False,
            "message": f"Could not read image file: {os.path.basename(image_path)}",
        }

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    variance = _laplacian_variance(gray)
    score = _variance_to_score(variance)
    is_readable = score >= Config.BLUR_THRESHOLD
    status = "CLEAR" if is_readable else "BLUR"

    message = (
        f"Document is clear (score {score}/100)."
        if is_readable
        else f"Document appears blurry or unreadable (score {score}/100). "
             f"Please re-upload a sharper scan/photo."
    )

    return {
        "score": score,
        "status": status,
        "is_readable": is_readable,
        "raw_variance": round(variance, 2),
        "message": message,
    }


def check_clarity(file_path: str) -> dict:
    """
    Entry point: handles both images and PDFs (renders first page for PDFs).
    """
    if is_pdf(file_path):
        tmp_dir = None
        try:
            image_path = pdf_first_page_to_image(file_path)
            tmp_dir = os.path.dirname(image_path)
            result = check_image_clarity(image_path)
            return result
        except Exception as e:
            log.error(f"Clarity check failed for PDF {file_path}: {e}")
            return {
                "score": 0,
                "status": "BLUR",
                "is_readable": False,
                "message": f"Could not process PDF for clarity check: {e}",
            }
        finally:
            if tmp_dir:
                cleanup_temp_dir(tmp_dir)
    else:
        return check_image_clarity(file_path)
