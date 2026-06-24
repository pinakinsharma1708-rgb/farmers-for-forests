"""
Extraction pipeline for Agreement documents (English / bilingual).
"""
from utils.file_utils import is_pdf
from utils.logger import get_logger
from pipeline.pdf_handler import pdf_to_images, cleanup_temp_dir
from pipeline.preprocessor import enhance_image
from pipeline.claude_vision import extract_multipage, ClaudeVisionError
from pipeline.land_record_extractor import _coerce_area_to_float

log = get_logger(__name__)


def extract_agreement(file_path: str) -> dict:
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

        result = extract_multipage(enhanced_pages, "AGREEMENT", key_field="farmer_name")
        result["land_area_hectares"] = _coerce_area_to_float(result.get("land_area_hectares"))
        if result.get("farmer_name"):
            result["farmer_name"] = result["farmer_name"].strip()

        result["_doc_type"] = "AGREEMENT"
        result["_source_file"] = file_path
        return result

    except ClaudeVisionError:
        raise
    except Exception as e:
        log.error(f"Agreement extraction failed for {file_path}: {e}")
        raise ClaudeVisionError(f"Agreement extraction failed: {e}")
    finally:
        if tmp_dir and is_pdf(file_path):
            cleanup_temp_dir(tmp_dir)
