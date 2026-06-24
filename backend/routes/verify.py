"""
POST /api/verify/<session_id>  - run extraction + cross verification
GET  /api/results/<session_id> - fetch a previously computed result
"""
import json
import os

from flask import Blueprint, jsonify

from utils.file_utils import session_dir, session_meta_path, session_result_path
from utils.logger import get_logger
from pipeline.land_record_extractor import extract_land_record
from pipeline.agreement_extractor import extract_agreement
from pipeline.id_extractor import extract_id_card
from pipeline.bank_extractor import extract_bank_passbook
from pipeline.claude_vision import extract_with_claude_vision, ClaudeVisionError
from pipeline.cross_verifier import run_cross_verification

log = get_logger(__name__)

verify_bp = Blueprint("verify", __name__)

_EXTRACTORS = {
    "LAND_RECORD": extract_land_record,
    "AGREEMENT": extract_agreement,
    "ID_CARD": extract_id_card,
    "BANK_PASSBOOK": extract_bank_passbook,
}

# Doc types we extract structured fields for via a generic single-call path
_GENERIC_EXTRACT_TYPES = {"DECLARATION"}


def _load_meta(session_id: str) -> dict:
    path = session_meta_path(session_id)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _extract_generic(file_path: str, doc_type: str) -> dict:
    from utils.file_utils import is_pdf
    from pipeline.pdf_handler import pdf_first_page_to_image, cleanup_temp_dir

    tmp_dir = None
    try:
        if is_pdf(file_path):
            image_path = pdf_first_page_to_image(file_path)
            tmp_dir = image_path.rsplit("/", 1)[0]
        else:
            image_path = file_path
        result = extract_with_claude_vision(image_path, doc_type)
        result["_doc_type"] = doc_type
        result["_source_file"] = file_path
        return result
    finally:
        if tmp_dir and is_pdf(file_path):
            cleanup_temp_dir(tmp_dir)


@verify_bp.route("/api/verify/<session_id>", methods=["POST"])
def verify_session(session_id):
    meta = _load_meta(session_id)
    if meta is None:
        return jsonify({"error": f"Unknown session_id: {session_id}"}), 404

    files = meta.get("files", [])

    extracted_by_type = {}
    clarity_by_type = {}
    extraction_errors = []

    for file_entry in files:
        if file_entry.get("error"):
            continue

        doc_type = file_entry.get("doc_type", "UNKNOWN")
        file_path = file_entry.get("saved_path")
        clarity_by_type[doc_type] = file_entry.get("clarity", {"score": 0, "status": "BLUR"})

        if doc_type in _EXTRACTORS:
            try:
                extracted_by_type[doc_type] = _EXTRACTORS[doc_type](file_path)
            except ClaudeVisionError as e:
                log.error(f"Extraction failed for {doc_type} ({file_path}): {e}")
                extraction_errors.append({"doc_type": doc_type, "error": str(e)})
            except Exception as e:
                log.error(f"Unexpected extraction error for {doc_type} ({file_path}): {e}")
                extraction_errors.append({"doc_type": doc_type, "error": str(e)})
        elif doc_type in _GENERIC_EXTRACT_TYPES:
            try:
                extracted_by_type[doc_type] = _extract_generic(file_path, doc_type)
            except Exception as e:
                log.warning(f"Generic extraction failed for {doc_type}: {e}")
                extraction_errors.append({"doc_type": doc_type, "error": str(e)})
        # Photos / attendance sheets / MOM / feedback forms: no structured
        # extraction required for the core checks, just counted for completeness.

    result = run_cross_verification(extracted_by_type, clarity_by_type)
    result["session_id"] = session_id
    if extraction_errors:
        result["extraction_errors"] = extraction_errors

    with open(session_result_path(session_id), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2, default=str)

    return jsonify(result)


@verify_bp.route("/api/results/<session_id>", methods=["GET"])
def get_results(session_id):
    path = session_result_path(session_id)
    if not os.path.exists(path):
        return jsonify({"error": f"No results found for session_id: {session_id}. "
                                  f"Run POST /api/verify/{session_id} first."}), 404
    with open(path, "r", encoding="utf-8") as f:
        return jsonify(json.load(f))
