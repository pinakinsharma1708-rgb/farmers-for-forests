/**
 * FarmerSummary - Card displaying extracted farmer details from land record.
 */

import React from "react";
import { User, MapPin, Ruler, Hash } from "lucide-react";
import type { ExtractedData } from "@/services/api";

interface FarmerSummaryProps {
  data: ExtractedData;
}

const FarmerSummary: React.FC<FarmerSummaryProps> = ({ data }) => {
  const fields = [
    { label: "Farmer Name", value: data.farmer_name, icon: User },
    { label: "Village", value: data.village, icon: MapPin },
    { label: "Taluka", value: data.taluka, icon: MapPin },
    { label: "District", value: data.district, icon: MapPin },
    { label: "Survey Number", value: data.survey_number, icon: Hash },
    { label: "Land Area", value: data.land_area_hectares ? `${data.land_area_hectares} ha` : null, icon: Ruler },
    { label: "PU ID", value: data.pu_id, icon: Hash },
  ];

  return (
    <div className="rounded-lg border border-gray-200 bg-white p-5 shadow-sm">
      <h3 className="mb-4 text-lg font-semibold text-gray-800">
        <User className="mr-2 inline h-5 w-5 text-blue-600" />
        Farmer Details
      </h3>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {fields.map(({ label, value, icon: Icon }) => (
          <div key={label} className="flex items-start gap-3">
            <Icon className="mt-0.5 h-4 w-4 flex-shrink-0 text-gray-400" />
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-gray-500">
                {label}
              </p>
              <p className="text-sm font-semibold text-gray-800">
                {value || (
                  <span className="italic text-gray-400">Not extracted</span>
                )}
              </p>
            </div>
          </div>
        ))}
      </div>

      {data.all_names && data.all_names.length > 1 && (
        <div className="mt-4 border-t pt-3">
          <p className="text-xs font-medium uppercase tracking-wide text-gray-500">
            All Names in Document
          </p>
          <div className="mt-1 flex flex-wrap gap-2">
            {data.all_names.map((name, i) => (
              <span
                key={i}
                className="rounded-full bg-blue-50 px-2 py-0.5 text-xs text-blue-700"
              >
                {name}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default FarmerSummary;
