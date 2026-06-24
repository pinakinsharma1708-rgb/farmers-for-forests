/**
 * ResultsDashboard - Complete verification results display.
 */

import React from "react";
import StatusBadge from "./StatusBadge";
import CheckCard from "./CheckCard";
import FarmerSummary from "./FarmerSummary";
import type { VerificationResult } from "@/services/api";

interface ResultsDashboardProps {
  result: VerificationResult;
  onDownloadReport: () => void;
}

const ResultsDashboard: React.FC<ResultsDashboardProps> = ({
  result,
  onDownloadReport,
}) => {
  const { overall_status, checks, extracted_data } = result;

  const bannerColors: Record<string, string> = {
    PASS: "bg-green-100 border-green-300 text-green-800",
    WARNING: "bg-yellow-100 border-yellow-300 text-yellow-800",
    FAIL: "bg-red-100 border-red-300 text-red-800",
  };
  const bannerClass = bannerColors[overall_status] || bannerColors.WARNING;

  return (
    <div className="space-y-6">
      {/* Overall Status Banner */}
      <div
        className={`rounded-lg border p-4 text-center ${bannerClass}`}
      >
        <div className="flex flex-col items-center gap-2 sm:flex-row sm:justify-between">
          <div className="flex items-center gap-3">
            <StatusBadge status={overall_status} size="lg" />
            <span className="text-lg font-semibold">
              {overall_status === "PASS"
                ? "All checks passed successfully"
                : overall_status === "FAIL"
                ? "Verification failed — review required"
                : "Verification passed with warnings"}
            </span>
          </div>
          <button
            onClick={onDownloadReport}
            className="mt-2 rounded-md bg-white px-4 py-2 text-sm font-semibold text-gray-700 shadow-sm transition-all hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-gray-400 sm:mt-0"
          >
            Download PDF Report
          </button>
        </div>
      </div>

      {/* Farmer Summary */}
      {extracted_data && (
        <FarmerSummary data={extracted_data} />
      )}

      {/* Check Cards Grid */}
      <div className="grid grid-cols-1 gap-4">
        <CheckCard
          title="Document Completeness"
          status={checks.completeness.status}
          message={checks.completeness.message}
          details={{
            present_docs: checks.completeness.present_docs,
            missing_docs: checks.completeness.missing_docs,
            mandatory_missing: checks.completeness.mandatory_missing,
          }}
        />

        <CheckCard
          title="Name Consistency"
          status={checks.name_consistency.status}
          message={checks.name_consistency.message}
          details={{
            names_found: checks.name_consistency.names_found,
            match_scores: checks.name_consistency.match_scores,
            declaration_required: checks.name_consistency.declaration_required,
            declaration_present: checks.name_consistency.declaration_present,
          }}
        />

        <CheckCard
          title="Land Area Consistency"
          status={checks.land_area_consistency.status}
          message={checks.land_area_consistency.message}
          details={{
            land_record_area: checks.land_area_consistency.land_record_area,
            agreement_area: checks.land_area_consistency.agreement_area,
            area_difference: checks.land_area_consistency.area_difference,
          }}
        />

        <CheckCard
          title="Document Clarity"
          status={checks.clarity.status}
          message={checks.clarity.message}
          details={checks.clarity.per_document}
        />
      </div>

      {/* Session Info */}
      <div className="text-center text-xs text-gray-400">
        Session ID: {result.session_id}
      </div>
    </div>
  );
};

export default ResultsDashboard;
