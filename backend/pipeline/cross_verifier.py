"""
Task 3 - Cross-Document Verification.
Runs Checks A-D against the extracted data of all uploaded documents for one
farmer, and Task 1's clarity results, producing the final structured result.
"""
from config import Config, DOC_TYPE_LABELS
from pipeline.name_matcher import names_match
from utils.logger import get_logger

log = get_logger(__name__)


def _status_rank(status: str) -> int:
    return {"PASS": 0, "WARNING": 1, "FAIL": 2}.get(status, 1)


def _overall_status(statuses: list) -> str:
    if any(s == "FAIL" for s in statuses):
        return "FAIL"
    if any(s == "WARNING" for s in statuses):
        return "WARNING"
    return "PASS"


# ---------------------------------------------------------------------------
# Check C - Document Completeness
# ---------------------------------------------------------------------------

def check_completeness(present_doc_types: list) -> dict:
    present = sorted(set(present_doc_types))
    all_types = [t for t in Config.DOC_TYPES if t != "UNKNOWN"]
    missing = [t for t in all_types if t not in present]
    mandatory_missing = [t for t in Config.MANDATORY_DOC_TYPES if t not in present]

    if mandatory_missing:
        status = "FAIL"
        names = ", ".join(DOC_TYPE_LABELS.get(t, t) for t in mandatory_missing)
        message = f"Missing mandatory document(s): {names}."
        if missing and len(missing) > len(mandatory_missing):
            extra = [m for m in missing if m not in mandatory_missing]
            extra_names = ", ".join(DOC_TYPE_LABELS.get(t, t) for t in extra)
            message += f" Also missing: {extra_names}."
    elif missing:
        status = "WARNING"
        names = ", ".join(DOC_TYPE_LABELS.get(t, t) for t in missing)
        message = f"All mandatory documents present. Optional documents missing: {names}."
    else:
        status = "PASS"
        message = "All document types present."

    return {
        "status": status,
        "present_docs": present,
        "missing_docs": missing,
        "mandatory_missing": mandatory_missing,
        "message": message,
    }


# ---------------------------------------------------------------------------
# Check A - Name Consistency
# ---------------------------------------------------------------------------

def check_name_consistency(extracted_by_type: dict, threshold: int = None) -> dict:
    threshold = threshold or Config.NAME_MATCH_THRESHOLD

    names_found = {
        "land_record": (extracted_by_type.get("LAND_RECORD") or {}).get("farmer_name"),
        "id_card": (extracted_by_type.get("ID_CARD") or {}).get("name"),
        "bank": (extracted_by_type.get("BANK_PASSBOOK") or {}).get("account_holder_name"),
        "agreement": (extracted_by_type.get("AGREEMENT") or {}).get("farmer_name"),
    }

    available = {k: v for k, v in names_found.items() if v}

    declaration_data = extracted_by_type.get("DECLARATION")
    declaration_present = declaration_data is not None

    if len(available) < 2:
        return {
            "status": "WARNING",
            "names_found": names_found,
            "match_scores": {},
            "declaration_required": False,
            "declaration_present": declaration_present,
            "message": "Not enough documents with extracted names to compare. "
                       "Upload at least two of: Land Record, ID Card, Bank Passbook, Agreement.",
        }

    # Compare every pair against the land_record name if present, else the
    # first available name as the anchor.
    anchor_key = "land_record" if "land_record" in available else next(iter(available))
    anchor_name = available[anchor_key]

    match_scores = {}
    mismatches = []
    for key, name in available.items():
        if key == anchor_key:
            continue
        result = names_match(anchor_name, name, threshold=threshold)
        score_key = f"{anchor_key}_vs_{key}"
        match_scores[score_key] = result["score"]
        if not result["match"]:
            mismatches.append((key, name, result["score"]))

    declaration_required = len(mismatches) > 0

    if not mismatches:
        status = "PASS"
        message = f"Names match across available documents (score >= {threshold})."
    elif declaration_required and declaration_present:
        status = "WARNING"
        mismatch_desc = "; ".join(f"{k}='{v}' (score {s})" for k, v, s in mismatches)
        message = (
            f"Name mismatch detected ({mismatch_desc}) but a Declaration document "
            f"is present resolving the discrepancy. Marked as RESOLVED."
        )
    else:
        status = "FAIL"
        mismatch_desc = "; ".join(f"{k}='{v}' (score {s})" for k, v, s in mismatches)
        message = (
            f"Name mismatch detected against {anchor_key} name '{anchor_name}': "
            f"{mismatch_desc}. A Declaration document is required to resolve this."
        )

    return {
        "status": status,
        "names_found": names_found,
        "match_scores": match_scores,
        "declaration_required": declaration_required,
        "declaration_present": declaration_present,
        "resolved": declaration_required and declaration_present,
        "message": message,
    }


# ---------------------------------------------------------------------------
# Check B - Land Area Consistency
# ---------------------------------------------------------------------------

def check_land_area_consistency(extracted_by_type: dict) -> dict:
    land_record = extracted_by_type.get("LAND_RECORD") or {}
    agreement = extracted_by_type.get("AGREEMENT") or {}

    land_record_area = land_record.get("land_area_hectares")
    agreement_area = agreement.get("land_area_hectares")

    if land_record_area is None:
        return {
            "status": "WARNING",
            "land_record_area": None,
            "agreement_area": agreement_area,
            "area_difference": None,
            "message": "Land Record area could not be extracted. Cannot verify consistency.",
        }

    if agreement_area is None:
        return {
            "status": "PASS" if "AGREEMENT" not in extracted_by_type else "WARNING",
            "land_record_area": land_record_area,
            "agreement_area": None,
            "area_difference": None,
            "message": "Agreement not uploaded or area not extracted. "
                       "Cannot verify land area consistency.",
        }

    diff = round(agreement_area - land_record_area, 4)

    if agreement_area <= land_record_area + 1e-6:
        status = "PASS"
        message = (
            f"Agreement area ({agreement_area} ha) is within Land Record area "
            f"({land_record_area} ha)."
        )
    else:
        status = "FAIL"
        message = (
            f"Agreement area ({agreement_area} ha) EXCEEDS Land Record area "
            f"({land_record_area} ha) by {abs(diff)} ha. This must be corrected."
        )

    return {
        "status": status,
        "land_record_area": land_record_area,
        "agreement_area": agreement_area,
        "area_difference": diff,
        "message": message,
    }


# ---------------------------------------------------------------------------
# Check (Clarity) - aggregates Task 1 results per document
# ---------------------------------------------------------------------------

def check_clarity_summary(clarity_by_type: dict) -> dict:
    per_document = {}
    unreadable = []
    for doc_type, clarity in clarity_by_type.items():
        per_document[doc_type] = {
            "score": clarity.get("score", 0),
            "status": clarity.get("status", "BLUR"),
        }
        if clarity.get("status") != "CLEAR":
            unreadable.append(doc_type)

    if not per_document:
        status = "WARNING"
        message = "No documents available to check clarity."
    elif unreadable:
        mandatory_unreadable = [d for d in unreadable if d in Config.MANDATORY_DOC_TYPES]
        status = "FAIL" if mandatory_unreadable else "WARNING"
        names = ", ".join(DOC_TYPE_LABELS.get(d, d) for d in unreadable)
        message = f"{names} unreadable. Please re-upload a clearer photo/scan."
    else:
        status = "PASS"
        message = "All documents are clear and readable."

    return {
        "status": status,
        "per_document": per_document,
        "unreadable_docs": unreadable,
        "message": message,
    }


# ---------------------------------------------------------------------------
# Master orchestrator
# ---------------------------------------------------------------------------

def run_cross_verification(extracted_by_type: dict, clarity_by_type: dict) -> dict:
    """
    extracted_by_type: {doc_type: extracted_data_dict, ...}
    clarity_by_type:   {doc_type: {"score": int, "status": str}, ...}
    Returns the full verification result dict (checks + extracted_data summary).
    """
    present_doc_types = list(extracted_by_type.keys()) or list(clarity_by_type.keys())

    completeness = check_completeness(present_doc_types)
    name_consistency = check_name_consistency(extracted_by_type)
    land_area = check_land_area_consistency(extracted_by_type)
    clarity = check_clarity_summary(clarity_by_type)

    overall_status = _overall_status([
        completeness["status"],
        name_consistency["status"],
        land_area["status"],
        clarity["status"],
    ])

    land_record = extracted_by_type.get("LAND_RECORD") or {}

    extracted_summary = {
        "farmer_name": land_record.get("farmer_name"),
        "village": land_record.get("village"),
        "taluka": land_record.get("taluka"),
        "district": land_record.get("district"),
        "pu_id": land_record.get("pu_id"),
        "survey_number": land_record.get("survey_number"),
        "land_area_hectares": land_record.get("land_area_hectares"),
        "all_names": land_record.get("all_names", []),
    }

    return {
        "overall_status": overall_status,
        "checks": {
            "completeness": completeness,
            "name_consistency": name_consistency,
            "land_area_consistency": land_area,
            "clarity": clarity,
        },
        "extracted_data": extracted_summary,
        "raw_extractions": extracted_by_type,
    }
