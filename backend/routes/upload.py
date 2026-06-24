"""
POST /api/upload
Accepts multipart/form-data with files[], runs clarity check + doc type
classification on each file immediately, and stores everything in a new
session directory.
"""
import json
import os

from flask import Blueprint, request, jsonify

from config import Config
from utils.file_utils import (
    allowed_file, safe_filename, new_session_id, new_file_id,
    session_dir, session_meta_path,
)
from utils.logger import get_logger
from pipeline.clarity_checker import check_clarity
from pipeline.doc_classifier import classify_document

log = get_logger(__name__)

upload_bp = Blueprint("upload", __name__)


@upload_bp.route("/api/upload", methods=["POST"])
def upload_files():
    files = request.files.getlist("files[]")
    if not files:
        files = request.files.getlist("files")

    if not files:
        return jsonify({"error": "No files provided. Use form field 'files[]'."}), 400

    session_id = new_session_id()
    s_dir = session_dir(session_id)

    file_results = []

    for f in files:
        if f.filename == "":
            continue
        if not allowed_file(f.filename):
            file_results.append({
                "file_id": None,
                "original_name": f.filename,
                "doc_type": "UNKNOWN",
                "saved_path": None,
                "error": "Unsupported file type. Allowed: pdf, jpg, jpeg, png, webp, gif",
            })
            continue

        file_id = new_file_id()
        fname = safe_filename(f.filename)
        stored_name = f"{file_id}_{fname}"
        saved_path = os.path.join(s_dir, stored_name)
        f.save(saved_path)

        try:
            clarity = check_clarity(saved_path)
        except Exception as e:
            log.error(f"Clarity check error for {saved_path}: {e}")
            clarity = {"score": 0, "status": "BLUR", "is_readable": False,
                       "message": f"Clarity check failed: {e}"}

        try:
            classification = classify_document(saved_path, original_filename=f.filename)
        except Exception as e:
            log.error(f"Classification error for {saved_path}: {e}")
            classification = {"doc_type": "UNKNOWN", "confidence": 0,
                               "reason": f"Classification failed: {e}"}

        file_entry = {
            "file_id": file_id,
            "original_name": f.filename,
            "doc_type": classification.get("doc_type", "UNKNOWN"),
            "doc_classification_confidence": classification.get("confidence", 0),
            "doc_classification_reason": classification.get("reason", ""),
            "clarity": {
                "score": clarity.get("score", 0),
                "status": clarity.get("status", "BLUR"),
                "is_readable": clarity.get("is_readable", clarity.get("status") == "CLEAR"),
                "message": clarity.get("message", ""),
            },
            "saved_path": saved_path,
        }
        file_results.append(file_entry)

    # Persist metadata so /api/verify can pick it up later
    meta = {"session_id": session_id, "files": file_results}
    with open(session_meta_path(session_id), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    return jsonify({"session_id": session_id, "files": file_results})
