"""
Central Claude Vision extraction module.

This is the core of the "no Google Vision API needed" design: we send the
document image straight to Claude with vision, and ask it to return
structured JSON. Claude reads Devanagari Marathi natively.
"""
import base64
import json
import re
import os

import anthropic

from config import Config
from utils.logger import get_logger

log = get_logger(__name__)


class ClaudeVisionError(Exception):
    """Raised when Claude Vision extraction fails irrecoverably."""
    pass


_client = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        if not Config.ANTHROPIC_API_KEY:
            raise ClaudeVisionError(
                "ANTHROPIC_API_KEY is not set. Add it to your .env file."
            )
        _client = anthropic.Anthropic(api_key=Config.ANTHROPIC_API_KEY)
    return _client


_MEDIA_TYPE_MAP = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "gif": "image/gif",
    "webp": "image/webp",
}


def _media_type_for(image_path: str) -> str:
    ext = image_path.lower().rsplit(".", 1)[-1]
    return _MEDIA_TYPE_MAP.get(ext, "image/jpeg")


def _encode_image(image_path: str) -> str:
    with open(image_path, "rb") as f:
        return base64.standard_b64encode(f.read()).decode("utf-8")


# ---------------------------------------------------------------------------
# Prompts per document type
# ---------------------------------------------------------------------------

PROMPTS = {
    "LAND_RECORD": """This is a Maharashtra government land record called 'Gaav Namuna Saat'
(गाव नमुना सात) or 7/12 extract (सातबारा उतारा) in Marathi (Devanagari script).
Extract ALL of the following and return ONLY valid JSON, nothing else, no markdown fences:
{
  "farmer_name": "primary occupant name from भोगवटादाराचे नाव column first row",
  "all_names": ["every person name found anywhere in the document"],
  "village": "गाव value",
  "taluka": "तालुका value",
  "district": "जिल्हा value",
  "pu_id": "PU-ID number",
  "survey_number": "भूमापन क्रमांक value",
  "land_area_hectares": 0.00,
  "document_date": "date if found",
  "account_entries": [{"account_number": "", "name": "", "area": ""}]
}
Use null for missing fields. Convert Devanagari digits to Arabic numerals for land_area_hectares.
Return raw JSON only.""",

    "AGREEMENT": """This is a farmer agreement document for a carbon credit program.
Extract and return ONLY valid JSON, no markdown fences:
{
  "farmer_name": "farmer name as written",
  "land_area_hectares": 0.00,
  "village": "village name",
  "survey_number": "survey/gut number",
  "agreement_date": "date of agreement",
  "program_duration_years": 0
}
Use null for missing fields. Return raw JSON only.""",

    "ID_CARD": """This is an Indian identity document (Aadhaar/Voter ID/PAN card).
Extract and return ONLY valid JSON, no markdown fences:
{
  "name": "full name exactly as printed",
  "id_number": "ID number (mask Aadhaar as XXXX XXXX 1234, show only last 4 digits)",
  "dob": "date of birth if shown",
  "id_type": "AADHAAR or VOTER_ID or PAN or UNKNOWN"
}
Use null for missing fields. Return raw JSON only.""",

    "BANK_PASSBOOK": """This is an Indian bank passbook first page.
Extract and return ONLY valid JSON, no markdown fences:
{
  "account_holder_name": "name exactly as printed",
  "account_number": "account number",
  "bank_name": "bank name",
  "ifsc_code": "IFSC code if shown",
  "branch_name": "branch name if shown"
}
Use null for missing fields. Return raw JSON only.""",

    "DECLARATION": """This is a declaration document (typed or handwritten) explaining a
name mismatch or other clarification for a farmer enrolled in a carbon credit program.
Extract and return ONLY valid JSON, no markdown fences:
{
  "declarant_name": "name of person making the declaration",
  "names_declared_same": ["list of name variants the declaration says refer to the same person"],
  "declaration_date": "date if found",
  "summary": "one sentence summary of what the declaration states"
}
Use null for missing fields. Return raw JSON only.""",

    "UNKNOWN": """Look at this document image and classify it for a farmer carbon-credit
enrollment bundle. Return ONLY valid JSON, no markdown fences:
{
  "doc_type": "one of: LAND_RECORD, AGREEMENT, ID_CARD, BANK_PASSBOOK, DECLARATION, FARMER_PHOTO, MEETING_PHOTO, WATER_PHOTO, ATTENDANCE_SHEET, MEETING_MOM, FEEDBACK_FORM, UNKNOWN",
  "confidence": 0,
  "reason": "brief explanation of why you classified it this way"
}
Definitions:
- LAND_RECORD: Maharashtra government 7/12 extract / Gaav Namuna Saat, Marathi tabular government form with village/taluka/district headers.
- AGREEMENT: a signed legal agreement document, may mention farmer name, land area, 40 years, carbon credits.
- ID_CARD: Aadhaar card, Voter ID, or PAN card with a photo and ID number.
- BANK_PASSBOOK: bank passbook front page with account number, IFSC, bank name.
- DECLARATION: a short typed or handwritten statement clarifying identity or name mismatch.
- FARMER_PHOTO: a plain photograph of a person (the farmer), no document/text overlay.
- MEETING_PHOTO: a photograph of a group of people / a meeting/gathering.
- WATER_PHOTO: a photograph of a water body, well, stream, pond, or water source.
- ATTENDANCE_SHEET: a sheet with rows of names and signatures for a meeting.
- MEETING_MOM: a typed "Minutes of Meeting" document.
- FEEDBACK_FORM: a stakeholder feedback / survey form.
- UNKNOWN: none of the above / cannot tell.
Return raw JSON only.""",
}


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _parse_json_response(text: str) -> dict:
    cleaned = _strip_code_fences(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Try to find the first {...} block in the text as a last resort
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise


def _call_claude_with_image(image_path: str, prompt: str, max_tokens: int = 1024) -> str:
    client = _get_client()
    image_data = _encode_image(image_path)
    media_type = _media_type_for(image_path)

    message = client.messages.create(
        model=Config.CLAUDE_MODEL,
        max_tokens=max_tokens,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": image_data,
                    },
                },
                {"type": "text", "text": prompt},
            ],
        }],
    )
    # message.content is a list of blocks; find the text block(s)
    text_parts = [block.text for block in message.content if getattr(block, "type", "") == "text"]
    return "\n".join(text_parts).strip()


def extract_with_claude_vision(image_path: str, doc_type: str) -> dict:
    """
    Send a single document image to Claude Vision and return structured
    extraction as a dict. Retries once with a stricter prompt if the first
    response is not valid JSON.
    """
    prompt = PROMPTS.get(doc_type, PROMPTS["UNKNOWN"])

    try:
        raw_text = _call_claude_with_image(image_path, prompt)
    except anthropic.APIError as e:
        raise ClaudeVisionError(f"Claude API error during extraction ({doc_type}): {e}")
    except Exception as e:
        raise ClaudeVisionError(f"Unexpected error calling Claude Vision: {e}")

    try:
        return _parse_json_response(raw_text)
    except (json.JSONDecodeError, AttributeError):
        log.warning(f"First JSON parse failed for {doc_type}, retrying with stricter prompt")
        strict_prompt = (
            prompt
            + "\n\nIMPORTANT: Your previous response was not valid JSON. "
              "Return ONLY the raw JSON object. Do not include any explanation, "
              "markdown formatting, or code fences. Start your response with { and end with }."
        )
        try:
            raw_text_retry = _call_claude_with_image(image_path, strict_prompt)
            return _parse_json_response(raw_text_retry)
        except Exception as e:
            raise ClaudeVisionError(
                f"Could not parse Claude's response as JSON for doc_type={doc_type}: {e}. "
                f"Raw response was: {raw_text[:300]}"
            )


def classify_document_with_claude(image_path: str) -> dict:
    """Auto-detect document type using Claude Vision."""
    return extract_with_claude_vision(image_path, "UNKNOWN")


def extract_multipage(image_paths: list, doc_type: str, key_field: str = None) -> dict:
    """
    Send page 1 first. If a key field (e.g. farmer_name / account_holder_name)
    comes back null and more pages exist, try page 2 as well and merge
    (preferring non-null values, concatenating list fields like all_names).
    """
    if not image_paths:
        raise ClaudeVisionError("No pages provided for extraction")

    result = extract_with_claude_vision(image_paths[0], doc_type)

    if key_field is None:
        key_field = "farmer_name"

    needs_more = result.get(key_field) in (None, "", "null")

    if needs_more and len(image_paths) > 1:
        try:
            second = extract_with_claude_vision(image_paths[1], doc_type)
            for k, v in second.items():
                if k not in result or result[k] in (None, "", "null"):
                    result[k] = v
                elif isinstance(result.get(k), list) and isinstance(v, list):
                    merged = list(result[k])
                    for item in v:
                        if item not in merged:
                            merged.append(item)
                    result[k] = merged
        except ClaudeVisionError as e:
            log.warning(f"Second-page extraction failed, continuing with page 1 result: {e}")

    return result
