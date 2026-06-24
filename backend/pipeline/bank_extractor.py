"""
Extraction pipeline for Bank Passbook first page.
"""
from utils.file_utils import is_pdf
from utils.logger import get_logger
from pipeline.pdf_handler import pdf_first_page_to_image, cleanup_temp_dir
from pipeline.preprocessor import enhance_image
from pipeline.claude_vision import extract_with_claude_vision, ClaudeVisionError

log = get_logger(__name__)


def extract_bank_passbook(file_path: str) -> dict:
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

        result = extract_with_claude_vision(enhanced, "BANK_PASSBOOK")

        if result.get("account_holder_name"):
            result["account_holder_name"] = result["account_holder_name"].strip()
        if result.get("ifsc_code"):
            result["ifsc_code"] = result["ifsc_code"].strip().upper()

        result["_doc_type"] = "BANK_PASSBOOK"
        result["_source_file"] = file_path
        return result

    except ClaudeVisionError:
        raise
    except Exception as e:
        log.error(f"Bank passbook extraction failed for {file_path}: {e}")
        raise ClaudeVisionError(f"Bank passbook extraction failed: {e}")
    finally:
        if tmp_dir and is_pdf(file_path):
            cleanup_temp_dir(tmp_dir)
