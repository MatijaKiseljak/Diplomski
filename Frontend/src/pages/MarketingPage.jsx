import { useEffect, useMemo, useRef, useState } from "react";
import "../App.css";

import {
  marketingSuggest,
  marketingGenerate,
  marketingGenerateFromSuggestion,
  marketingApprove,
  marketingList,
  marketingRetrieve,
} from "../api/marketingApi";

const CONTENT_TYPES = [
  { value: "social_post", label: "Social post" },
  { value: "email", label: "Email / Newsletter" },
  { value: "ad_copy", label: "Ad copy" },
  { value: "blog", label: "Blog" },
  { value: "product_description", label: "Product description" },
];

const TONES = [
  { value: "friendly", label: "Friendly" },
  { value: "professional", label: "Professional" },
  { value: "sales", label: "Sales" },
  { value: "short", label: "Short" },
  { value: "neutral", label: "Neutral" },
];

export default function MarketingPage() {
  const suggestionsRef = useRef(null);

  const [type, setType] = useState("social_post");
  const [tone, setTone] = useState("friendly");
  const [title, setTitle] = useState("");
  const [inputDescription, setInputDescription] = useState("");
  const [language, setLanguage] = useState("hr");
  const [length, setLength] = useState(120);

  const [suggestionsRecord, setSuggestionsRecord] = useState(null);
  const suggestions = useMemo(
    () => suggestionsRecord?.ai_meta?.suggestions || [],
    [suggestionsRecord]
  );
  const [selectedSuggestionIndex, setSelectedSuggestionIndex] = useState(null);

  const [generatedRecord, setGeneratedRecord] = useState(null);
  const [history, setHistory] = useState([]);

  const [loadingSuggest, setLoadingSuggest] = useState(false);
  const [loadingGenerate, setLoadingGenerate] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [error, setError] = useState("");

  async function refreshHistory() {
    setLoadingHistory(true);
    setError("");
    try {
      const data = await marketingList();
      setHistory(Array.isArray(data) ? data : data?.results || []);
    } catch (e) {
      setError(e.message || "Greška kod liste.");
    } finally {
      setLoadingHistory(false);
    }
  }

  useEffect(() => {
    refreshHistory();
  }, []);

  async function onSuggest() {
    setLoadingSuggest(true);
    setError("");
    try {
      const rec = await marketingSuggest({ language });
      setSuggestionsRecord(rec);
      setSelectedSuggestionIndex(null);

      setTimeout(() => {
        suggestionsRef.current?.scrollIntoView({
          behavior: "smooth",
          block: "start",
        });
      }, 50);

      refreshHistory();
    } catch (e) {
      setError(e.message || "Greška kod suggest.");
    } finally {
      setLoadingSuggest(false);
    }
  }

  async function onGenerateManual() {
    setLoadingGenerate(true);
    setError("");
    try {
      const rec = await marketingGenerate({
        type,
        tone,
        title,
        input_description: inputDescription,
        language,
        length: length ? Number(length) : null,
      });
      setGeneratedRecord(rec);
      refreshHistory();
    } catch (e) {
      setError(e.message || "Greška kod generate.");
    } finally {
      setLoadingGenerate(false);
    }
  }

  async function onGenerateFromSuggestion() {
    if (!suggestionsRecord || selectedSuggestionIndex === null) return;

    setLoadingGenerate(true);
    setError("");
    try {
      const rec = await marketingGenerateFromSuggestion(suggestionsRecord.id, {
        index: selectedSuggestionIndex,
        type,
        tone,
        title,
        language,
        length: length ? Number(length) : null,
      });
      setGeneratedRecord(rec);
      refreshHistory();
    } catch (e) {
      setError(e.message || "Greška kod generate_from_suggestion.");
    } finally {
      setLoadingGenerate(false);
    }
  }

  async function onApprove() {
    if (!generatedRecord?.id || generatedRecord?.status === "approved") return;
    setError("");
    try {
      const updated = await marketingApprove(generatedRecord.id);
      setGeneratedRecord(updated);
      refreshHistory();
    } catch (e) {
      setError(e.message || "Greška kod approve.");
    }
  }

  function copyToClipboard(text) {
    if (!text) return;
    navigator.clipboard?.writeText(text).catch(() => {});
  }

  function formatDate(dt) {
    if (!dt) return "";
    try {
      return new Date(dt).toLocaleString();
    } catch {
      return "";
    }
  }

  return (
    <div className="m-page">
      {/* Header */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          gap: 12,
          alignItems: "flex-end",
        }}
      >
        <div>
          <h1 style={{ margin: 0 }}>Marketing</h1>
          <div style={{ opacity: 0.8, marginTop: 6 }}>
            Suggest → Generate from suggestion → Approve
          </div>
        </div>

        <div style={{ display: "flex", gap: 8 }}>
          <button
            className="btn"
            onClick={refreshHistory}
            disabled={loadingHistory}
          >
            {loadingHistory ? "Loading..." : "Refresh"}
          </button>
          <button className="btn" onClick={onSuggest} disabled={loadingSuggest}>
            {loadingSuggest ? "Suggesting..." : "Suggest"}
          </button>
        </div>
      </div>

      {/* Error */}
      {error ? <div className="m-error">{error}</div> : null}

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "420px 1fr",
          gap: 16,
          marginTop: 16,
        }}
      >
        {/* Form */}
        <div className="m-card">
          <h3 style={{ marginTop: 0 }}>Generate</h3>

          <label style={{ display: "block", marginTop: 10 }}>Type</label>
          <select
            value={type}
            onChange={(e) => setType(e.target.value)}
            style={{ width: "100%" }}
          >
            {CONTENT_TYPES.map((x) => (
              <option key={x.value} value={x.value}>
                {x.label}
              </option>
            ))}
          </select>

          <label style={{ display: "block", marginTop: 10 }}>Tone</label>
          <select
            value={tone}
            onChange={(e) => setTone(e.target.value)}
            style={{ width: "100%" }}
          >
            {TONES.map((x) => (
              <option key={x.value} value={x.value}>
                {x.label}
              </option>
            ))}
          </select>

          <label style={{ display: "block", marginTop: 10 }}>
            Title (optional)
          </label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            style={{ width: "100%" }}
          />


          <label style={{ display: "block", marginTop: 10 }}>Language</label>
          <input
            type="text"
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            style={{ width: "100%" }}
          />

          <label style={{ display: "block", marginTop: 10 }}>Length</label>
          <input
            type="number"
            value={length}
            onChange={(e) => setLength(e.target.value)}
            style={{ width: "100%" }}
          />

          <label style={{ display: "block", marginTop: 10 }}>
            Opis proizvoda/kampanje
          </label>
          <textarea
            value={inputDescription}
            onChange={(e) => setInputDescription(e.target.value)}
            rows={6}
            style={{ width: "100%" }}
            placeholder="Npr. Najava akcije na laptopima -15% do nedjelje..."
          />

          <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
            <button
              className="btn"
              onClick={onGenerateManual}
              disabled={loadingGenerate}
            >
              {loadingGenerate ? "Generating..." : "Generate"}
            </button>

            <button
              className="btn"
              onClick={onGenerateFromSuggestion}
              disabled={
                loadingGenerate ||
                !suggestionsRecord ||
                selectedSuggestionIndex === null
              }
            >
              Generate from suggestion
            </button>
          </div>
        </div>

        {/* Suggestions + Output */}
        <div style={{ display: "grid", gridTemplateRows: "auto 1fr", gap: 16 }}>
          {/* Suggestions */}
          <div ref={suggestionsRef} className="m-card">
            <h3 style={{ marginTop: 0 }}>Suggestions</h3>

            {!suggestionsRecord ? (
              <div style={{ opacity: 0.7 }}>Klikni “Suggest” za generiranje ideja.</div>
            ) : suggestions.length === 0 ? (
              <div style={{ opacity: 0.7 }}>Nema suggestions u responseu.</div>
            ) : (
              <div style={{ display: "grid", gap: 10 }}>
                {suggestions.map((s, idx) => {
                  const active = idx === selectedSuggestionIndex;
                  return (
                    <div
                      key={idx}
                      onClick={() => setSelectedSuggestionIndex(idx)}
                      className={`m-suggestion ${active ? "is-active" : ""}`}
                    >
                      <div className="m-suggestion__title">{s.title}</div>
                      <div className="m-suggestion__reason">{s.reason}</div>
                      <div className="m-suggestion__line">
                        <span className="m-suggestion__label">Offer:</span>{" "}
                        {s.offer}
                      </div>
                      {Array.isArray(s.channels) && s.channels.length ? (
                        <div className="m-suggestion__channels">
                          Channels: {s.channels.join(", ")}
                        </div>
                      ) : null}
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Generated content */}
          <div className="m-card">
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: 10,
              }}
            >
              <h3 style={{ margin: 0 }}>Generated content</h3>
              <div style={{ display: "flex", gap: 8 }}>
                <button
                  className="btn"
                  onClick={() => copyToClipboard(generatedRecord?.generated_text)}
                  disabled={!generatedRecord?.generated_text}
                >
                  Copy
                </button>
                <button
                  className="btn"
                  onClick={onApprove}
                  disabled={
                    !generatedRecord?.id || generatedRecord?.status === "approved"
                  }
                >
                  Approve
                </button>
              </div>
            </div>

            {!generatedRecord ? (
              <div style={{ marginTop: 10, opacity: 0.7 }}>
                Generate manual ili iz suggestion da vidiš rezultat.
              </div>
            ) : (
              <div style={{ marginTop: 10 }}>
                <div style={{ opacity: 0.8, marginBottom: 8 }}>
                  #{generatedRecord.id} • {generatedRecord.type} •{" "}
                  {generatedRecord.tone} • status: <b>{generatedRecord.status}</b>
                </div>
                <textarea
                  className="m-output"
                  readOnly
                  value={generatedRecord.generated_text || ""}
                  rows={14}
                />
              </div>
            )}
          </div>
        </div>
      </div>

      {/* History */}
      <div className="m-card" style={{ marginTop: 16 }}>
        <h3 style={{ marginTop: 0 }}>History</h3>
        {history.length === 0 ? (
          <div style={{ opacity: 0.7 }}>Nema zapisa.</div>
        ) : (
          <div style={{ display: "grid", gap: 8 }}>
            {history.slice(0, 10).map((x) => (
              <div key={x.id} className="m-historyItem">
                <div style={{ minWidth: 0 }}>
                  <div
                    style={{
                      fontWeight: 700,
                      whiteSpace: "nowrap",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                    }}
                  >
                    #{x.id} • {x.title || "(no title)"}
                  </div>
                  <div style={{ opacity: 0.8 }}>
                    {x.type} • {x.tone} • status: {x.status}
                    {x.created_at ? ` • ${formatDate(x.created_at)}` : ""}
                  </div>
                </div>

                <button
                  className="btn"
                  onClick={async () => {
                    setError("");
                    try {
                      const full = await marketingRetrieve(x.id);
                      if (full.type === "suggestions") {
                        setSuggestionsRecord(full);
                        setSelectedSuggestionIndex(null);

                        setTimeout(() => {
                          suggestionsRef.current?.scrollIntoView({
                            behavior: "smooth",
                            block: "start",
                          });
                        }, 50);
                      } else {
                        setGeneratedRecord(full);
                      }
                    } catch (e) {
                      setError(e.message || "Greška kod otvaranja zapisa.");
                    }
                  }}
                >
                  Open
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}