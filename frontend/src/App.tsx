/**
 * App.tsx - Main application component.
 * 
 * Orchestrates the document verification workflow:
 * 1. Upload files via drag-and-drop
 * 2. Display uploaded files with classifications
 * 3. Run verification
 * 4. Show results dashboard with download option
 */

import { useState, useCallback } from "react";
import { TreePine, AlertCircle } from "lucide-react";
import UploadZone from "@/components/UploadZone";
import DocumentList from "@/components/DocumentList";
import VerifyButton from "@/components/VerifyButton";
import ResultsDashboard from "@/components/ResultsDashboard";
import {
  uploadFiles,
  runVerification,
  getReportUrl,
  type UploadResponse,
  type VerificationResult,
  type UploadedFile,
} from "@/services/api";

function App() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const [uploading, setUploading] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [result, setResult] = useState<VerificationResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleUpload = useCallback(async (newFiles: File[]) => {
    // Reset previous results when uploading new files
    setResult(null);
    setError(null);
    setUploading(true);

    try {
      const response: UploadResponse = await uploadFiles(newFiles);
      setSessionId(response.session_id);
      setFiles(response.files);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Upload failed";
      setError(message);
      console.error("Upload error:", err);
    } finally {
      setUploading(false);
    }
  }, []);

  const handleVerify = useCallback(async () => {
    if (!sessionId) return;

    setVerifying(true);
    setError(null);
    setResult(null);

    try {
      const verificationResult = await runVerification(sessionId);
      setResult(verificationResult);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Verification failed";
      setError(message);
      console.error("Verification error:", err);
    } finally {
      setVerifying(false);
    }
  }, [sessionId]);

  const handleRemoveFile = useCallback((index: number) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
    // Reset results when files change
    setResult(null);
  }, []);

  const handleDownloadReport = useCallback(() => {
    if (sessionId) {
      window.open(getReportUrl(sessionId), "_blank");
    }
  }, [sessionId]);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="border-b bg-white shadow-sm">
        <div className="mx-auto max-w-6xl px-4 py-5 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-green-100">
              <TreePine className="h-6 w-6 text-green-700" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-gray-900">
                Farmers For Forests
              </h1>
              <p className="text-sm text-gray-500">
                Carbon Credit Program — Document Verification
              </p>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Upload Section */}
        <section className="mb-8">
          <h2 className="mb-4 text-lg font-semibold text-gray-800">
            Step 1: Upload Documents
          </h2>
          <UploadZone onUpload={handleUpload} loading={uploading} />
        </section>

        {/* Error Display */}
        {error && (
          <div className="mb-6 rounded-lg border border-red-200 bg-red-50 p-4">
            <div className="flex items-start gap-3">
              <AlertCircle className="mt-0.5 h-5 w-5 flex-shrink-0 text-red-500" />
              <div>
                <p className="font-medium text-red-800">Error</p>
                <p className="text-sm text-red-700">{error}</p>
              </div>
            </div>
          </div>
        )}

        {/* Document List */}
        {files.length > 0 && (
          <section className="mb-8">
            <DocumentList files={files} onRemove={handleRemoveFile} />
          </section>
        )}

        {/* Verify Button */}
        {files.length > 0 && !result && (
          <section className="mb-8 flex justify-center">
            <VerifyButton
              onClick={handleVerify}
              loading={verifying}
              disabled={files.length === 0}
            />
          </section>
        )}

        {/* Verification Loading */}
        {verifying && (
          <div className="mb-8 rounded-lg border border-blue-200 bg-blue-50 p-6 text-center">
            <div className="mx-auto mb-3 h-10 w-10 animate-spin rounded-full border-4 border-blue-200 border-t-blue-600" />
            <p className="font-medium text-blue-800">
              Running AI verification...
            </p>
            <p className="mt-1 text-sm text-blue-600">
              This may take 1-2 minutes as we extract and cross-check all
              documents.
            </p>
          </div>
        )}

        {/* Results Dashboard */}
        {result && (
          <section>
            <h2 className="mb-4 text-lg font-semibold text-gray-800">
              Verification Results
            </h2>
            <ResultsDashboard
              result={result}
              onDownloadReport={handleDownloadReport}
            />
          </section>
        )}

        {/* Info Cards */}
        {!result && !files.length && (
          <section className="mt-10 grid grid-cols-1 gap-4 sm:grid-cols-3">
            <InfoCard
              title="Land Record (7/12)"
              description="Upload the Maharashtra land record extract in Marathi. AI extracts farmer name, village, survey number, and land area."
            />
            <InfoCard
              title="Agreement & ID"
              description="Upload the farmer agreement and photo ID (Aadhaar/Voter ID). AI verifies name consistency across all documents."
            />
            <InfoCard
              title="Bank Passbook"
              description="Upload the bank passbook first page. AI extracts account details for carbon credit payments."
            />
          </section>
        )}
      </main>

      {/* Footer */}
      <footer className="mt-12 border-t bg-white">
        <div className="mx-auto max-w-6xl px-4 py-6 text-center text-sm text-gray-500">
          <p>Farmers For Forests — Carbon Credit Program Document AI System</p>
          <p className="mt-1">Powered by Anthropic Claude Vision</p>
        </div>
      </footer>
    </div>
  );
}

/**
 * Info card for the landing page.
 */
function InfoCard({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <div className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      <h3 className="mb-2 font-semibold text-gray-800">{title}</h3>
      <p className="text-sm text-gray-600">{description}</p>
    </div>
  );
}

export default App;
