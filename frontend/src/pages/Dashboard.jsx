import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getDashboard } from "../services/api";
import SavingCard from "../components/SavingCard";

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    getDashboard(1)
      .then((res) => setData(res.data))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="page">
        <div className="loading-state">
          <div className="spinner" />
          <div className="loading-text">Daten werden geladen...</div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="page">
        <div className="error-banner">{error}</div>
      </div>
    );
  }

  const stats = data?.user_stats;
  const rec = data?.recommendation;

  return (
    <div className="page">
      <h1 className="page-title">Hallo!</h1>
      <p className="page-subtitle">Dein Einkaufs-Navi im Überblick</p>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-value">{stats?.total_receipts || 0}</div>
          <div className="stat-label">Kassenbons</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats?.total_items || 0}</div>
          <div className="stat-label">Artikel</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{(stats?.total_spent || 0).toFixed(2)}&euro;</div>
          <div className="stat-label">Gesamtausgaben</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{(stats?.avg_weekly_spend || 0).toFixed(2)}&euro;</div>
          <div className="stat-label">Pro Woche</div>
        </div>
      </div>

      {rec && rec.saving > 0 && (
        <Link to="/recommendation" style={{ textDecoration: "none" }}>
          <SavingCard
            saving={rec.saving}
            store={rec.best_store}
            day={rec.best_day}
            coverage={rec.coverage}
            confidence={rec.confidence}
          />
        </Link>
      )}

      {(!rec || rec.saving <= 0) && (
        <div className="card">
          <div className="card-label">Empfehlung</div>
          <div className="empty-state" style={{ padding: "20px 0" }}>
            <span className="empty-icon">{"\u{1F4A1}"}</span>
            <div className="empty-title">Noch keine Empfehlung</div>
            <div className="empty-text">
              Lade Kassenbons hoch, um Sparvorschläge zu erhalten.
            </div>
          </div>
        </div>
      )}

      <div className="card">
        <div className="card-header">
          <span className="card-label">Aktive Angebote</span>
          <span style={{ fontWeight: 700, fontSize: "1.125rem" }}>
            {data?.active_offers_count || 0}
          </span>
        </div>
      </div>

      {data?.recent_items?.length > 0 && (
        <>
          <div className="section-title">Letzte Artikel</div>
          <div className="card">
            <ul className="item-list">
              {data.recent_items.slice(0, 5).map((item, i) => (
                <li key={i} className="item-row">
                  <div className="item-info">
                    <div className="item-name">{item.product_label}</div>
                    {item.cluster_name && (
                      <div className="item-cluster">{item.cluster_name}</div>
                    )}
                  </div>
                  <div className="item-price">{item.price.toFixed(2)}&euro;</div>
                </li>
              ))}
            </ul>
          </div>
        </>
      )}

      {stats?.top_clusters?.length > 0 && (
        <>
          <div className="section-title">Top Produkte</div>
          <div className="card">
            <ul className="item-list">
              {stats.top_clusters.map((c, i) => (
                <li key={i} className="item-row">
                  <div className="item-info">
                    <div className="item-name">{c.cluster_name}</div>
                    <div className="item-cluster">{c.purchase_count}x gekauft</div>
                  </div>
                  <div className="item-price">&#8709; {c.avg_price.toFixed(2)}&euro;</div>
                </li>
              ))}
            </ul>
          </div>
        </>
      )}
    </div>
  );
}
