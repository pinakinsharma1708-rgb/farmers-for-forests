"""
GET /api/report/<session_id> - generate and download a PDF report.
"""
import json
import os

from flask import Blueprint, jsonify, send_file

from utils.file_utils import session_dir, session_result_path
from utils.logger import get_logger
from pipeline.report_generator import generate_pdf_report

log = get_logger(__name__)

report_bp = Blueprint("report", __name__)


@report_bp.route("/api/report/<session_id>", methods=["GET"])
def download_report(session_id):
    result_path = session_result_path(session_id)
    if not os.path.exists(result_path):
        return jsonify({"error": f"No results found for session_id: {session_id}. "
                                  f"Run POST /api/verify/{session_id} first."}), 404

    with open(result_path, "r", encoding="utf-8") as f:
        result = json.load(f)

    pdf_path = os.path.join(session_dir(session_id), "verification_report.pdf")
    try:
        generate_pdf_report(result, pdf_path, session_id=session_id)
    except Exception as e:
        log.error(f"Report generation failed for session {session_id}: {e}")
        return jsonify({"error": f"Report generation failed: {e}"}), 500

    farmer_name = (result.get("extracted_data") or {}).get("farmer_name") or "farmer"
    safe_name = "".join(c for c in farmer_name if c.isalnum() or c in (" ", "_")).strip() or "farmer"
    download_name = f"verification_report_{safe_name}_{session_id[:8]}.pdf"

    return send_file(
        pdf_path,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=download_name,
    )
