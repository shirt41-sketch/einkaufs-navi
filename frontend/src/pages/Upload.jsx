import React, { useRef, useState } from "react";
import { uploadReceipt } from "../services/api";
import ConfidenceBadge from "../components/ConfidenceBadge";

const STEPS = [
  { key: "upload", label: "Bild hochladen" },
  { key: "ocr", label: "Text erkennen (OCR)" },
  { key: "parse", label: "Artikel extrahieren" },
  { key: "done", label: "Fertig!" },
];

export default function Upload() {
  const fileRef = useRef(null);
  const [dragOver, setDragOver] = useState(false);
  const [step, setStep] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const processFile = async (file) => {
    if (!file) return;
    setError(null);
    setResult(null);

    setStep("upload");
    try {
      setStep("ocr");
      await new Promise((r) => setTimeout(r, 400));
      setStep("parse");
      const res = await uploadReceipt(file);
      setStep("done");
      setResult(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || "Fehler beim Hochladen");
      setStep(null);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) processFile(file);
  };

  const currentStepIdx = STEPS.findIndex((s) => s.key === step);

  return (
    <div className="page">
      <h1 className="page-title">Kassenbon scannen</h1>
      <p className="page-subtitle">Fotografiere deinen Kassenbon</p>

      {error && <div className="error-banner">{error}</div>}

      {!step && !result && (
        <div
          className={`upload-zone${dragOver ? " drag-over" : ""}`}
          onClick={() => fileRef.current?.click()}
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
        >
          <span className="upload-zone-icon">{"\u{1F4F8}"}</span>
          <div className="upload-zone-text">
            Kassenbon fotografieren oder Bild hochladen
          </div>
          <div className="upload-zone-hint">JPG, PNG - Tippe zum Auswählen</div>
          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            capture="environment"
            className="upload-input"
            onChange={(e) => processFile(e.target.files[0])}
          />
        </div>
      )}

      {step && !result && (
        <div className="card">
          <div className="processing-steps">
            {STEPS.map((s, i) => {
              let cls = "step-pending";
              let icon = "\u{25CB}";
              if (i < currentStepIdx) {
                cls = "step-done";
                icon = "\u{2713}";
              } else if (i === currentStepIdx) {
                cls = "step-active";
                icon = "\u{25CF}";
              }
              return (
                <div key={s.key} className={`step ${cls}`}>
                  <div className="step-icon">{icon}</div>
                  <div className="step-label">{s.label}</div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {result && (
        <>
          <div className="card" style={{ textAlign: "center" }}>
            <span style={{ fontSize: "2rem" }}>{"\u{2705}"}</span>
            <div style={{ fontWeight: 700, marginTop: 8 }}>
              {result.items_count} Artikel erkannt
            </div>
            <div style={{ fontSize: "0.875rem", color: "var(--text-secondary)", marginTop: 4 }}>
              Kassenbon #{result.id} erfolgreich verarbeitet
            </div>
          </div>

          <button
            className="btn btn-primary btn-block"
            style={{ marginTop: 16 }}
            onClick={() => {
              setStep(null);
              setResult(null);
              setError(null);
            }}
          >
            Weiteren Bon scannen
          </button>
        </>
      )}
    </div>
  );
}
