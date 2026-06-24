"""
Extraction pipeline for Photo ID cards (Aadhaar / Voter ID / PAN).
"""
import re

from utils.file_utils import is_pdf
from utils.logger import get_logger
from pipeline.pdf_handler import pdf_first_page_to_image, cleanup_temp_dir
from pipeline.preprocessor import enhance_image
from pipeline.claude_vision import extract_with_claude_vision, ClaudeVisionError

log = get_logger(__name__)


def _mask_aadhaar(id_number: str, id_type: str) -> str:
    if not id_number or not isinstance(id_number, str):
        return id_number
    if id_type != "AADHAAR":
        return id_number
    digits = re.sub(r"\D", "", id_number)
    if len(digits) >= 4:
        last4 = digits[-4:]
        return f"XXXX XXXX {last4}"
    return id_number


def extract_id_card(file_path: str) -> dict:
    tmp_dir = None
    try:
        if is_pdf(file_path):
            image_path = pdf_first_page_to_image(file_path)
            tmp_dir = image_path.rsplit("/", 1)[0]
        else:
            image_path = file_path

        try:
            enhanced = enhance_image(image_path)
        except Exception as e:
            log.warning(f"Preprocessing failed for {image_path}, using original: {e}")
            enhanced = image_path

        result = extract_with_claude_vision(enhanced, "ID_CARD")

        id_type = result.get("id_type", "UNKNOWN")
        result["id_number"] = _mask_aadhaar(result.get("id_number"), id_type)
        if result.get("name"):
            result["name"] = result["name"].strip()

        result["_doc_type"] = "ID_CARD"
        result["_source_file"] = file_path
        return result

    except ClaudeVisionError:
        raise
    except Exception as e:
        log.error(f"ID card extraction failed for {file_path}: {e}")
        raise ClaudeVisionError(f"ID card extraction failed: {e}")
    finally:
        if tmp_dir and is_pdf(file_path):
            cleanup_temp_dir(tmp_dir)
