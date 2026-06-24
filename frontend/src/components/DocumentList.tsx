/**
 * DocumentList - Grid of uploaded file cards with doc type and clarity info.
 */

import React from "react";
import { FileText, Image, X } from "lucide-react";
import StatusBadge from "./StatusBadge";
import type { UploadedFile } from "@/services/api";

interface DocumentListProps {
  files: UploadedFile[];
  onRemove?: (index: number) => void;
}

const DOC_TYPE_COLORS: Record<string, string> = {
  LAND_RECORD: "bg-amber-100 text-amber-800",
  AGREEMENT: "bg-blue-100 text-blue-800",
  ID_CARD: "bg-purple-100 text-purple-800",
  BANK_PASSBOOK: "bg-emerald-100 text-emerald-800",
  DECLARATION: "bg-pink-100 text-pink-800",
  FARMER_PHOTO: "bg-cyan-100 text-cyan-800",
  MEETING_PHOTO: "bg-indigo-100 text-indigo-800",
  WATER_PHOTO: "bg-sky-100 text-sky-800",
  ATTENDANCE_SHEET: "bg-violet-100 text-violet-800",
  MEETING_MOM: "bg-teal-100 text-teal-800",
  FEEDBACK_FORM: "bg-orange-100 text-orange-800",
  UNKNOWN: "bg-gray-100 text-gray-600",
};

const DocumentList: React.FC<DocumentListProps> = ({ files, onRemove }) => {
  if (!files || files.length === 0) return null;

  return (
    <div className="mt-6">
      <h3 className="mb-3 text-lg font-semibold text-gray-800">
        Uploaded Documents ({files.length})
      </h3>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {files.map((file, index) => {
          const isPdf = file.original_name.toLowerCase().endsWith(".pdf");
          const Icon = isPdf ? FileText : Image;
          const isBlurry = file.clarity?.status === "BLUR";
          const typeColor =
            DOC_TYPE_COLORS[file.doc_type] || DOC_TYPE_COLORS.UNKNOWN;

          return (
            <div
              key={file.file_id}
              className={`group relative flex items-start gap-3 rounded-lg border bg-white p-3 shadow-sm transition-all hover:shadow-md ${
                isBlurry ? "border-red-300 bg-red-50" : "border-gray-200"
              }`}
            >
              {onRemove && (
                <button
                  onClick={() => onRemove(index)}
                  className="absolute right-2 top-2 rounded-full p-1 text-gray-400 opacity-0 transition-opacity hover:bg-red-100 hover:text-red-600 group-hover:opacity-100"
                  title="Remove file"
                >
                  <X className="h-4 w-4" />
                </button>
              )}

              <div
                className={`flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg ${
                  isBlurry ? "bg-red-100" : "bg-gray-100"
                }`}
              >
                <Icon
                  className={`h-5 w-5 ${
                    isBlurry ? "text-red-500" : "text-gray-500"
                  }`}
                />
              </div>

              <div className="min-w-0 flex-1">
                <p
                  className="truncate text-sm font-medium text-gray-800"
                  title={file.original_name}
                >
                  {file.original_name}
                </p>

                <div className="mt-1 flex flex-wrap items-center gap-1.5">
                  <span
                    className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${typeColor}`}
                  >
                    {file.doc_type.replace(/_/g, " ")}
                  </span>

                  {file.clarity && (
                    <span className="flex items-center gap-1">
                      <span
                        className={`inline-block h-2 w-2 rounded-full ${
                          file.clarity.status === "CLEAR"
                            ? "bg-green-500"
                            : file.clarity.status === "BLUR"
                            ? "bg-red-500"
                            : "bg-gray-400"
                        }`}
                      />
                      <span className="text-xs text-gray-500">
                        {file.clarity.status} ({file.clarity.score})
                      </span>
                    </span>
                  )}
                </div>

                {file.error && (
                  <p className="mt-1 text-xs text-red-600">{file.error}</p>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default DocumentList;
