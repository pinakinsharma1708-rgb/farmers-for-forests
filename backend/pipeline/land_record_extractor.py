"""
Orchestrates extraction for 7/12 (Gaav Namuna Saat) land record documents.
"""
import re

from utils.file_utils import is_pdf
from utils.logger import get_logger
from pipeline.pdf_handler import pdf_to_images, cleanup_temp_dir
from pipeline.preprocessor import enhance_image
from pipeline.claude_vision import extract_multipage, ClaudeVisionError

log = get_logger(__name__)

WATERMARK_NOISE = ["ई महाभूमि", "महाभूमि", "महाराष्ट्र शासन", "ई-महाभूमि"]

# Devanagari digit -> Arabic digit map, used as a safety net in case Claude
# leaves a numeral un-converted.
_DEVANAGARI_DIGITS = "०१२३४५६७८९"


def _devanagari_to_arabic_numeral_string(s: str) -> str:
    if not isinstance(s, str):
        return s
    out = []
    for ch in s:
        if ch in _DEVANAGARI_DIGITS:
            out.append(str(_DEVANAGARI_DIGITS.index(ch)))
        else:
            out.append(ch)
    return "".join(out)


def _coerce_area_to_float(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        normalized = _devanagari_to_arabic_numeral_string(value)
        match = re.search(r"[\d]+\.?\d*", normalized)
        if match:
            try:
                return float(match.group(0))
            except ValueError:
                return None
    return None


def _clean_names(names) -> list:
    if not names or not isinstance(names, list):
        return []
    cleaned = []
    seen = set()
    for name in names:
        if not name or not isinstance(name, str):
            continue
        name = name.strip()
        if any(noise in name for noise in WATERMARK_NOISE):
            continue
        if name in WATERMARK_NOISE:
            continue
        if not name:
            continue
        if name not in seen:
            seen.add(name)
            cleaned.append(name)
    return cleaned


def extract_land_record(file_path: str) -> dict:
    """
    Full pipeline for a Land Record document:
    PDF -> page images -> preprocess -> Claude Vision -> post-process.
    Returns a standardized dict (see PROMPTS['LAND_RECORD'] schema).
    """
    tmp_dir = None
    try:
        if is_pdf(file_path):
            page_images = pdf_to_images(file_path)
            tmp_dir = page_images[0].rsplit("/", 1)[0] if page_images else None
        else:
            page_images = [file_path]

        enhanced_pages = []
        for p in page_images:
            try:
                enhanced_pages.append(enhance_image(p))
            except Exception as e:
                log.warning(f"Preprocessing failed for {p}, using original: {e}")
                enhanced_pages.append(p)

        result = extract_multipage(enhanced_pages, "LAND_RECORD", key_field="farmer_name")

        result["land_area_hectares"] = _coerce_area_to_float(result.get("land_area_hectares"))
        result["all_names"] = _clean_names(result.get("all_names"))
        if result.get("farmer_name"):
            result["farmer_name"] = result["farmer_name"].strip()

        result["_doc_type"] = "LAND_RECORD"
        result["_source_file"] = file_path
        return result

    except ClaudeVisionError:
        raise
    except Exception as e:
        log.error(f"Land record extraction failed for {file_path}: {e}")
        raise ClaudeVisionError(f"Land record extraction failed: {e}")
    finally:
        if tmp_dir and is_pdf(file_path):
            cleanup_temp_dir(tmp_dir)
