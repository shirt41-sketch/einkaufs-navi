import React from "react";
import ConfidenceBadge from "./ConfidenceBadge";

export default function SavingCard({ saving, store, day, coverage, confidence }) {
  if (!saving || saving <= 0) return null;

  return (
    <div className="saving-card">
      <div className="saving-label">Deine Ersparnis</div>
      <div className="saving-amount">{saving.toFixed(2)} EUR</div>
      <div className="saving-detail">
        {store && day
          ? `Am besten ${day} bei ${store} einkaufen`
          : store
          ? `Empfohlen: ${store}`
          : "Optimierung deines Einkaufs"}
      </div>
      <div className="saving-meta">
        {coverage != null && (
          <div className="saving-meta-item">
            <strong>{(coverage * 100).toFixed(0)}%</strong>
            Abdeckung
          </div>
        )}
        {confidence != null && (
          <div className="saving-meta-item">
            <ConfidenceBadge value={confidence} />
          </div>
        )}
      </div>
    </div>
  );
}
