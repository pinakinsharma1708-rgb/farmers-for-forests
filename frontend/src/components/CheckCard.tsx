/**
 * CheckCard - Expandable card showing a single verification check result.
 */

import React, { useState } from "react";
import StatusBadge from "./StatusBadge";
import { ChevronDown, ChevronUp } from "lucide-react";

interface CheckCardProps {
  title: string;
  status: "PASS" | "WARNING" | "FAIL" | string;
  message: string;
  details?: Record<string, unknown>;
}

const CheckCard: React.FC<CheckCardProps> = ({ title, status, message, details }) => {
  const [expanded, setExpanded] = useState(false);

  const statusBorderColors: Record<string, string> = {
    PASS: "border-l-green-500",
    WARNING: "border-l-yellow-500",
    FAIL: "border-l-red-500",
    CLEAR: "border-l-green-500",
    BLUR: "border-l-red-500",
    UNKNOWN: "border-l-gray-400",
  };

  const borderColor = statusBorderColors[status] || "border-l-gray-400";

  const renderDetails = () => {
    if (!details || !expanded) return null;

    return (
      <div className="mt-3 rounded-md bg-gray-50 p-3 text-sm">
        {Object.entries(details).map(([key, value]) => {
          // Skip internal keys
          if (key.startsWith("_")) return null;

          let displayValue: React.ReactNode;

          if (value === null || value === undefined) {
            displayValue = <span className="italic text-gray-400">Not found</span>;
          } else if (Array.isArray(value)) {
            displayValue = (
              <span>{value.length > 0 ? value.join(", ") : "None"}</span>
            );
          } else if (typeof value === "object") {
            displayValue = (
              <pre className="mt-1 overflow-x-auto rounded bg-gray-100 p-2 text-xs">
                {JSON.stringify(value, null, 2)}
              </pre>
            );
          } else {
            displayValue = <span>{String(value)}</span>;
          }

          const displayKey = key
            .replace(/_/g, " ")
            .replace(/([A-Z])/g, " $1")
            .trim()
            .replace(/^\w/, (c) => c.toUpperCase());

          return (
            <div key={key} className="mb-2">
              <span className="font-medium text-gray-600">{displayKey}:</span>{" "}
              <span className="text-gray-800">{displayValue}</span>
            </div>
          );
        })}
      </div>
    );
  };

  return (
    <div
      className={`rounded-lg border border-gray-200 border-l-4 ${borderColor} bg-white p-4 shadow-sm transition-shadow hover:shadow-md`}
    >
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex w-full items-center justify-between text-left"
      >
        <div className="flex items-center gap-3">
          <StatusBadge status={status} size="sm" />
          <h3 className="text-lg font-semibold text-gray-800">{title}</h3>
        </div>
        {expanded ? (
          <ChevronUp className="h-5 w-5 text-gray-400" />
        ) : (
          <ChevronDown className="h-5 w-5 text-gray-400" />
        )}
      </button>

      <p className="mt-2 text-sm text-gray-600">{message}</p>

      {renderDetails()}
    </div>
  );
};

export default CheckCard;
