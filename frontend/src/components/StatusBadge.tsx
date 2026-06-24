/**
 * StatusBadge - Displays a colored pill badge for PASS / WARNING / FAIL states.
 */

import React from "react";

interface StatusBadgeProps {
  status: "PASS" | "WARNING" | "FAIL" | "CLEAR" | "BLUR" | "UNKNOWN" | string;
  size?: "sm" | "md" | "lg";
}

const STATUS_CONFIG: Record<string, { label: string; icon: string; className: string }> = {
  PASS: {
    label: "PASS",
    icon: "\u2713",
    className: "bg-green-100 text-green-800 border-green-300",
  },
  CLEAR: {
    label: "CLEAR",
    icon: "\u2713",
    className: "bg-green-100 text-green-800 border-green-300",
  },
  WARNING: {
    label: "WARNING",
    icon: "\u26A0",
    className: "bg-yellow-100 text-yellow-800 border-yellow-300",
  },
  FAIL: {
    label: "FAIL",
    icon: "\u2717",
    className: "bg-red-100 text-red-800 border-red-300",
  },
  BLUR: {
    label: "BLUR",
    icon: "\u2717",
    className: "bg-red-100 text-red-800 border-red-300",
  },
  UNKNOWN: {
    label: "UNKNOWN",
    icon: "?",
    className: "bg-gray-100 text-gray-600 border-gray-300",
  },
};

const StatusBadge: React.FC<StatusBadgeProps> = ({ status, size = "md" }) => {
  const config = STATUS_CONFIG[status] || STATUS_CONFIG.UNKNOWN;

  const sizeClasses = {
    sm: "px-2 py-0.5 text-xs",
    md: "px-3 py-1 text-sm",
    lg: "px-4 py-1.5 text-base",
  };

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border font-semibold ${config.className} ${sizeClasses[size]}`}
    >
      <span>{config.icon}</span>
      <span>{config.label}</span>
    </span>
  );
};

export default StatusBadge;
