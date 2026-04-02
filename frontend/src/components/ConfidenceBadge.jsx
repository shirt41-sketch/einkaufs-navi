import React from "react";

export default function ConfidenceBadge({ value }) {
  if (value == null) return null;
  const v = typeof value === "string" ? parseFloat(value) : value;

  let cls, label;
  if (v >= 0.8) {
    cls = "badge-high";
    label = "Hoch";
  } else if (v >= 0.6) {
    cls = "badge-medium";
    label = "Mittel";
  } else {
    cls = "badge-low";
    label = "Niedrig";
  }

  return <span className={`badge ${cls}`}>{label}</span>;
}
