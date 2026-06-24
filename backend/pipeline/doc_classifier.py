"""
Task 3, Check D - Document Type Classification.
Combines a fast filename heuristic with Claude Vision classification.
"""
import os

from utils.file_utils import is_pdf
from utils.logger import get_logger
from pipeline.pdf_handler import pdf_first_page_to_image, cleanup_temp_dir
from pipeline.claude_vision import classify_document_with_claude, ClaudeVisionError

log = get_logger(__name__)

_FILENAME_HEURISTICS = [
    (["7_12", "7-12", "712", "satbara", "saatbara", "sat_bara", "landrecord", "land_record", "gaav", "gav_namuna", "namuna_saat"], "LAND_RECORD"),
    (["agreement", "contract", "mou"], "AGREEMENT"),
    (["aadhar", "aadhaar", "voter", "pan_card", "pancard", "id_card", "idcard"], "ID_CARD"),
    (["passbook", "bank", "ifsc"], "BANK_PASSBOOK"),
    (["declaration", "affidavit"], "DECLARATION"),
    (["farmer_photo", "farmerphoto", "selfie"], "FARMER_PHOTO"),
    (["meeting_photo", "meetingphoto", "group_photo"], "MEETING_PHOTO"),
    (["water", "well", "pond", "stream"], "WATER_PHOTO"),
    (["attendance"], "ATTENDANCE_SHEET"),
    (["mom", "minutes_of_meeting", "minutes"], "MEETING_MOM"),
    (["feedback"], "FEEDBACK_FORM"),
]


def filename_heuristic(filename: str) -> str:
    """First-pass guess from filename only. Returns 'UNKNOWN' if no match."""
    lower = filename.lower()
    for keywords, doc_type in _FILENAME_HEURISTICS:
        for kw in keywords:
            if kw in lower:
                return doc_type
    return "UNKNOWN"


def classify_document(file_path: str, original_filename: str = None) -> dict:
    """
    Returns {"doc_type": str, "confidence": int, "reason": str}.
    Uses filename heuristic first; if it's confident, skips the Claude call
    for speed/cost. Otherwise falls back to Claude Vision classification.
    """
    original_filename = original_filename or os.path.basename(file_path)
    heuristic_guess = filename_heuristic(original_filename)

    if heuristic_guess != "UNKNOWN":
        return {
            "doc_type": heuristic_guess,
            "confidence": 70,
            "reason": f"Matched filename pattern for {heuristic_guess}",
        }

    tmp_dir = None
    try:
        if is_pdf(file_path):
            image_path = pdf_first_page_to_image(file_path)
            tmp_dir = image_path.rsplit("/", 1)[0]
        else:
            image_path = file_path

        result = classify_document_with_claude(image_path)
        return {
            "doc_type": result.get("doc_type", "UNKNOWN"),
            "confidence": result.get("confidence", 50),
            "reason": result.get("reason", "Classified via Claude Vision"),
        }
    except ClaudeVisionError as e:
        log.warning(f"Claude classification failed for {file_path}: {e}")
        return {
            "doc_type": "UNKNOWN",
            "confidence": 0,
            "reason": f"Classification failed: {e}",
        }
    finally:
        if tmp_dir and is_pdf(file_path):
            cleanup_temp_dir(tmp_dir)
