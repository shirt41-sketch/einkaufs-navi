import React, { useEffect, useState } from "react";
import { getRecommendation } from "../services/api";
import SavingCard from "../components/SavingCard";
import ConfidenceBadge from "../components/ConfidenceBadge";

export default function Recommendation() {
  const [recs, setRecs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [tab, setTab] = useState("store_switch");

  const load = () => {
    setLoading(true);
    setError(null);
    getRecommendation(1)
      .then((res) => setRecs(res.data))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const storeRec = recs.find((r) => r.mode === "store_switch");
  const inStoreRec = recs.find((r) => r.mode === "in_store");
  const active = tab === "store_switch" ? storeRec : inStoreRec;

  if (loading) {
    return (
      <div className="page">
        <div className="loading-state">
          <div className="spinner" />
          <div className="loading-text">Empfehlung wird berechnet...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="page">
      <h1 className="page-title">Empfehlung</h1>
      <p className="page-subtitle">Basierend auf deinem Einkaufsverhalten</p>

      <div className="refresh-row">
        <button className="refresh-btn" onClick={load}>
          {"\u{21BB}"} Aktualisieren
        </button>
      </div>

      {error && <div className="error-banner">{error}</div>}

      <div className="tabs">
        <button
          className={`tab${tab === "store_switch" ? " active" : ""}`}
          onClick={() => setTab("store_switch")}
        >
          Markt wechseln
        </button>
        <button
          className={`tab${tab === "in_store" ? " active" : ""}`}
          onClick={() => setTab("in_store")}
        >
          Im Laden optimieren
        </button>
      </div>

      {!active || (active.saving <= 0 && active.drivers.length === 0) ? (
        <div className="empty-state">
          <span className="empty-icon">{"\u{1F50D}"}</span>
          <div className="empty-title">Noch keine zuverlässige Empfehlung</div>
          <div className="empty-text">
            Mehr Kassenbons hochladen für bessere Ergebnisse.
          </div>
        </div>
      ) : (
        <>
          <SavingCard
            saving={active.saving}
            store={active.best_store}
            day={active.best_day}
            coverage={active.coverage}
            confidence={active.confidence}
          />

          <div className="card">
            <div className="coverage-row">
              <span className="coverage-label">Abdeckung</span>
              <div className="coverage-track">
                <div className="progress-track">
                  <div
                    className={`progress-fill ${
                      active.coverage >= 0.7
                        ? "progress-fill-green"
                        : active.coverage >= 0.5
                        ? "progress-fill-yellow"
                        : "progress-fill-red"
                    }`}
                    style={{ width: `${(active.coverage * 100).toFixed(0)}%` }}
                  />
                </div>
              </div>
              <span className="coverage-value">
                {(active.coverage * 100).toFixed(0)}%
              </span>
            </div>

            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                marginTop: 8,
              }}
            >
              <span style={{ fontSize: "0.8125rem", color: "var(--text-secondary)" }}>
                Vertrauen
              </span>
              <ConfidenceBadge value={active.confidence} />
            </div>
          </div>

          {active.message && (
            <div className="message-card">{active.message}</div>
          )}

          {active.drivers?.length > 0 && (
            <>
              <div className="section-title">
                {tab === "store_switch" ? "Spar-Treiber" : "Tausch-Vorschläge"}
              </div>

              {tab === "in_store" ? (
                active.drivers.map((d, i) => (
                  <div key={i} className="swap-card">
                    <div className="swap-header">
                      <span className="swap-arrow">
                        <span className="swap-from">
                          {d.baseline_price.toFixed(2)}&euro;
                        </span>
                        {" \u2192 "}
                        <span className="swap-to">
                          {d.offer_price.toFixed(2)}&euro;
                        </span>
                      </span>
                      <span className="swap-saving">
                        -{d.saving.toFixed(2)}&euro;
                      </span>
                    </div>
                    <div style={{ fontSize: "0.875rem" }}>
                      <strong>{d.cluster_name}</strong>
                      <span
                        style={{
                          color: "var(--text-secondary)",
                          marginLeft: 8,
                        }}
                      >
                        bei {d.store_name}
                      </span>
                    </div>
                  </div>
                ))
              ) : (
                <div className="card">
                  <ul className="driver-list">
                    {active.drivers.map((d, i) => (
                      <li key={i} className="driver-row">
                        <div>
                          <div className="driver-name">{d.cluster_name}</div>
                          <div
                            style={{
                              fontSize: "0.75rem",
                              color: "var(--text-muted)",
                            }}
                          >
                            {d.baseline_price.toFixed(2)}&euro; {"\u2192"}{" "}
                            {d.offer_price.toFixed(2)}&euro; bei {d.store_name}
                          </div>
                        </div>
                        <div className="driver-saving">
                          -{d.saving.toFixed(2)}&euro;
                        </div>
                      </li>
                    ))}
                  </ul>

                  <div className="total-savings">
                    <span className="total-savings-label">Gesamt-Ersparnis</span>
                    <span className="total-savings-value">
                      {active.saving.toFixed(2)}&euro;
                    </span>
                  </div>
                </div>
              )}
            </>
          )}
        </>
      )}
    </div>
  );
}
