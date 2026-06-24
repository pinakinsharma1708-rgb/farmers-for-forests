"""
Central configuration for the Farmers For Forests document verification system.
All values are loaded from environment variables (.env file) with sane defaults.
"""
import os
from dotenv import load_dotenv

load_dotenv()


def _bool(val, default=False):
    if val is None:
        return default
    return str(val).strip().lower() in ("1", "true", "yes", "on")


class Config:
    # --- Anthropic / Claude ---
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")

    # --- Fallback OCR ---
    USE_TESSERACT_FALLBACK = _bool(os.getenv("USE_TESSERACT_FALLBACK"), True)
    TESSERACT_LANG = os.getenv("TESSERACT_LANG", "mar+eng")

    # --- Storage ---
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "./uploads")
    MAX_CONTENT_LENGTH = 20 * 1024 * 1024  # 20MB

    # --- Thresholds ---
    BLUR_THRESHOLD = int(os.getenv("BLUR_THRESHOLD", 40))
    NAME_MATCH_THRESHOLD = int(os.getenv("NAME_MATCH_THRESHOLD", 80))

    # --- Document type constants ---
    DOC_TYPES = [
        "LAND_RECORD",
        "AGREEMENT",
        "ID_CARD",
        "BANK_PASSBOOK",
        "DECLARATION",
        "FARMER_PHOTO",
        "MEETING_PHOTO",
        "WATER_PHOTO",
        "ATTENDANCE_SHEET",
        "MEETING_MOM",
        "FEEDBACK_FORM",
        "UNKNOWN",
    ]

    MANDATORY_DOC_TYPES = ["LAND_RECORD", "AGREEMENT", "ID_CARD", "BANK_PASSBOOK"]

    ALLOWED_EXTENSIONS = {"pdf", "jpg", "jpeg", "png", "webp", "gif"}

    # --- Flask ---
    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    FLASK_DEBUG = _bool(os.getenv("FLASK_DEBUG"), True)

    @classmethod
    def ensure_dirs(cls):
        os.makedirs(cls.UPLOAD_FOLDER, exist_ok=True)


# Friendly display names for doc types, used in UI / reports
DOC_TYPE_LABELS = {
    "LAND_RECORD": "Land Record (7/12)",
    "AGREEMENT": "Agreement",
    "ID_CARD": "Photo ID Card",
    "BANK_PASSBOOK": "Bank Passbook",
    "DECLARATION": "Declaration",
    "FARMER_PHOTO": "Farmer Photo",
    "MEETING_PHOTO": "Meeting Photo",
    "WATER_PHOTO": "Water Source Photo",
    "ATTENDANCE_SHEET": "Attendance Sheet",
    "MEETING_MOM": "Minutes of Meeting",
    "FEEDBACK_FORM": "Stakeholder Feedback Form",
    "UNKNOWN": "Unknown Document",
}
