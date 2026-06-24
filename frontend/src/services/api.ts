/**
 * API service for the Document Verification System.
 * Handles file upload, verification, and report download.
 */

const BASE = import.meta.env.VITE_API_URL || "http://localhost:5000";

export interface UploadResponse {
  session_id: string;
  files: UploadedFile[];
}

export interface UploadedFile {
  file_id: string;
  original_name: string;
  doc_type: string;
  doc_classification_confidence?: number;
  doc_classification_reason?: string;
  clarity: ClarityResult;
  saved_path: string | null;
  error?: string;
}

export interface ClarityResult {
  score: number;
  status: "CLEAR" | "BLUR" | "UNKNOWN";
  is_readable: boolean;
  message: string;
}

export interface VerificationResult {
  session_id: string;
  overall_status: "PASS" | "WARNING" | "FAIL";
  checks: {
    completeness: CompletenessCheck;
    name_consistency: NameConsistencyCheck;
    land_area_consistency: LandAreaCheck;
    clarity: ClarityCheck;
  };
  extracted_data: ExtractedData;
}

export interface CompletenessCheck {
  status: "PASS" | "WARNING" | "FAIL";
  present_docs: string[];
  missing_docs: string[];
  mandatory_missing: string[];
  message: string;
}

export interface NameConsistencyCheck {
  status: "PASS" | "WARNING" | "FAIL";
  names_found: Record<string, string | null>;
  match_scores: Record<string, number>;
  declaration_required: boolean;
  declaration_present: boolean;
  message: string;
}

export interface LandAreaCheck {
  status: "PASS" | "WARNING" | "FAIL";
  land_record_area: number | null;
  agreement_area: number | null;
  area_difference: number | null;
  message: string;
}

export interface ClarityCheck {
  status: "PASS" | "WARNING" | "FAIL";
  per_document: Record<string, { score: number; status: string }>;
  unreadable_docs: string[];
  message: string;
}

export interface ExtractedData {
  farmer_name: string | null;
  village: string | null;
  taluka: string | null;
  district: string | null;
  pu_id: string | null;
  survey_number: string | null;
  land_area_hectares: number | null;
  all_names: string[];
}

/**
 * Upload files for a farmer's document bundle.
 */
export const uploadFiles = async (files: File[]): Promise<UploadResponse> => {
  const form = new FormData();
  files.forEach((f) => form.append("files[]", f));

  const res = await fetch(`${BASE}/api/upload`, {
    method: "POST",
    body: form,
  });

  if (!res.ok) {
    const error = await res.json();
    throw new Error(error.error || "Upload failed");
  }

  return res.json();
};

/**
 * Run verification on all uploaded documents for a session.
 */
export const runVerification = async (
  sessionId: string
): Promise<VerificationResult> => {
  const res = await fetch(`${BASE}/api/verify/${sessionId}`, {
    method: "POST",
  });

  if (!res.ok) {
    const error = await res.json();
    throw new Error(error.error || "Verification failed");
  }

  return res.json();
};

/**
 * Get cached verification results for a session.
 */
export const getResults = async (
  sessionId: string
): Promise<VerificationResult> => {
  const res = await fetch(`${BASE}/api/results/${sessionId}`);

  if (!res.ok) {
    const error = await res.json();
    throw new Error(error.error || "Failed to fetch results");
  }

  return res.json();
};

/**
 * Get URL for downloading the PDF report.
 */
export const getReportUrl = (sessionId: string): string =>
  `${BASE}/api/report/${sessionId}`;
