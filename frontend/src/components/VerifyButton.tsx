/**
 * VerifyButton - Button to trigger verification and show loading state.
 */

import React from "react";
import { Loader2, Play } from "lucide-react";

interface VerifyButtonProps {
  onClick: () => void;
  loading: boolean;
  disabled: boolean;
}

const VerifyButton: React.FC<VerifyButtonProps> = ({ onClick, loading, disabled }) => {
  return (
    <button
      onClick={onClick}
      disabled={disabled || loading}
      className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition-all hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
    >
      {loading ? (
        <>
          <Loader2 className="h-5 w-5 animate-spin" />
          Running Verification...
        </>
      ) : (
        <>
          <Play className="h-5 w-5" />
          Run Verification
        </>
      )}
    </button>
  );
};

export default VerifyButton;
