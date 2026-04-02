import React, { useEffect, useState } from "react";
import { getDashboard } from "../services/api";

export default function ParsedItems() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getDashboard(1)
      .then((res) => setItems(res.data.recent_items || []))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="page">
        <div className="loading-state">
          <div className="spinner" />
          <div className="loading-text">Artikel werden geladen...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="page">
      <h1 className="page-title">Deine Artikel</h1>
      <p className="page-subtitle">{items.length} erkannte Produkte</p>

      {items.length === 0 ? (
        <div className="empty-state">
          <span className="empty-icon">{"\u{1F4CB}"}</span>
          <div className="empty-title">Noch keine Artikel</div>
          <div className="empty-text">
            Scanne deinen ersten Kassenbon, um Artikel zu sehen.
          </div>
        </div>
      ) : (
        <div className="card">
          <ul className="item-list">
            {items.map((item, i) => (
              <li key={i} className="item-row">
                <div className="item-info">
                  <div className="item-name">{item.product_label}</div>
                  {item.cluster_name && (
                    <div className="item-cluster">{item.cluster_name}</div>
                  )}
                  {item.quantity > 1 && (
                    <div className="item-cluster">{item.quantity}x</div>
                  )}
                </div>
                <div className="item-price">{item.price.toFixed(2)}&euro;</div>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
