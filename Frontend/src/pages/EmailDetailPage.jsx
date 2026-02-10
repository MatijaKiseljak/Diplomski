// EmailDetailPage.jsx
// Stranica za prikaz detalja jednog maila (ruta: /emails/:id)

import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import "../App.css";

const API_BASE_URL = "http://127.0.0.1:8000/api";

const AI_CATEGORY_LABELS = {
  uncategorized: "Nekategorizirano",

  product_availability: "Dostupnost artikla",
  quote_request: "Upit za ponudu / R1",
  bulk_discount: "Količinski popust",
  product_recommendation: "Preporuka proizvoda",
  technical_product_question: "Tehničko pitanje",

  order_problem: "Problem s narudžbom",
  order_status: "Status narudžbe",

  complaint: "Reklamacija",
  return_request: "Povrat / odustanak",

  invoice_documentation: "Računi i dokumentacija",
  general_inquiry: "Općeniti upit",

  spam: "Spam",
  legal_sensitive: "Pravni slučaj",
};

const AI_ALLOWED_RESPONSE_LABELS = {
  full: "AI može predložiti kompletan odgovor",
  draft: "AI može predložiti nacrt (za pregled)",
  none: "AI ne smije generirati odgovor",
};

function formatDateTime(value) {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return d.toLocaleString("hr-HR");
}

function formatConfidence(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return n.toFixed(2);
}

export default function EmailDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [mail, setMail] = useState(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // AI generate
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");

  // Editor state (textarea)
  const [replyText, setReplyText] = useState("");

  // Save states
  const [saveLoading, setSaveLoading] = useState(false);
  const [saveError, setSaveError] = useState("");
  const [saveInfo, setSaveInfo] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    async function loadMail() {
      setLoading(true);
      setError("");

      try {
        const res = await fetch(`${API_BASE_URL}/emails/${id}/`, {
          signal: controller.signal,
        });

        if (!res.ok) {
          if (res.status === 404) throw new Error("Mail nije pronađen (404).");
          throw new Error(`Greška pri dohvaćanju maila (${res.status}).`);
        }

        const data = await res.json();
        setMail(data);

        // Inicijalni tekst editora:
        // 1) draft_reply (ako postoji)
        // 2) ai_suggested_reply (ako postoji)
        // 3) response (ako postoji)
        const initial =
          (data?.draft_reply || "").trim() ||
          (data?.ai_suggested_reply || "").trim() ||
          (data?.response || "").trim() ||
          "";
        setReplyText(initial);
      } catch (err) {
        if (err.name !== "AbortError") setError(err.message || "Nepoznata greška.");
      } finally {
        setLoading(false);
      }
    }

    if (id) loadMail();
    return () => controller.abort();
  }, [id]);

  const subject = mail?.subject ?? mail?.title ?? "—";
  const recipient = mail?.recipient_email ?? mail?.recepient_email ?? "—";

  const aiCategory = useMemo(() => {
    const raw = mail?.ai_category;
    return raw ? String(raw).toLowerCase() : "uncategorized";
  }, [mail]);

  const aiCategoryLabel = AI_CATEGORY_LABELS[aiCategory] || "Nekategorizirano";

  const aiAllowedResponseRaw = (mail?.ai_allowed_response || "").toLowerCase();
  const aiAllowedResponseLabel =
    AI_ALLOWED_RESPONSE_LABELS[aiAllowedResponseRaw] || (mail?.ai_allowed_response ?? "—");

  const getStatusBadgeClass = (value) => {
    const v = (value || "").toLowerCase();
    if (v === "new") return "badge badge--status-new";
    if (v === "in_progress") return "badge badge--status-progress";
    if (v === "closed") return "badge badge--status-closed";
    if (v === "spam") return "badge badge--status-spam";
    return "badge";
  };

  const getPriorityBadgeClass = (value) => {
    const v = (value || "").toLowerCase();
    if (v === "high") return "badge badge--prio-high";
    if (v === "normal") return "badge badge--prio-normal";
    if (v === "low") return "badge badge--prio-low";
    return "badge";
  };

  // Helper: PATCH email
  const patchEmail = async (payload) => {
    const res = await fetch(`${API_BASE_URL}/emails/${id}/`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data?.detail || `Greška pri spremanju (${res.status}).`);
    }
    return data;
  };

  // Generate AI: poziva backend i refresh-a mail state + popuni editor
  const generateAI = async () => {
    if (!mail?.id) return;

    setAiLoading(true);
    setAiError("");
    setSaveInfo("");

    try {
      const res = await fetch(`${API_BASE_URL}/ai/analyze-email/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email_id: mail.id }),
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data?.detail || "Greška pri AI analizi.");
      }

      // osvježi mail state lokalno
      setMail((prev) => ({
        ...prev,
        ai_summary: data.ai_summary ?? prev?.ai_summary,
        ai_suggested_reply: data.ai_suggested_reply ?? prev?.ai_suggested_reply,
      }));

      // popuni editor AI prijedlogom (ako ga ima)
      if ((data.ai_suggested_reply || "").trim()) {
        setReplyText(data.ai_suggested_reply);
      }
    } catch (err) {
      setAiError(err.message || "Nepoznata greška.");
    } finally {
      setAiLoading(false);
    }
  };

  // Spremi draft (draft_reply)
  const saveDraft = async () => {
    setSaveLoading(true);
    setSaveError("");
    setSaveInfo("");

    try {
      const updated = await patchEmail({ draft_reply: replyText });

      setMail((prev) => ({ ...prev, draft_reply: updated.draft_reply }));
      setSaveInfo("Draft je spremljen.");
    } catch (err) {
      setSaveError(err.message || "Nepoznata greška.");
    } finally {
      setSaveLoading(false);
    }
  };

  // Spremi final odgovor (response). Opcionalno: promijeni status u in_progress
  const saveResponse = async () => {
    setSaveLoading(true);
    setSaveError("");
    setSaveInfo("");

    try {
      const updated = await patchEmail({
        response: replyText,
        status: "in_progress",
      });

      setMail((prev) => ({
        ...prev,
        response: updated.response,
        status: updated.status ?? prev?.status,
      }));

      setSaveInfo("Odgovor je spremljen (status: in_progress).");
    } catch (err) {
      setSaveError(err.message || "Nepoznata greška.");
    } finally {
      setSaveLoading(false);
    }
  };

  return (
    <div className="page">
      <div className="contentWrap">
        <div className="detailHeader">
          <div className="detailHeaderLeft">
            <button type="button" onClick={() => navigate(-1)} disabled={loading} className="btn">
              Nazad
            </button>

            <button
              type="button"
              onClick={generateAI}
              disabled={loading || aiLoading || !mail}
              className="btn"
              title="Generiraj AI sažetak i predloženi odgovor"
            >
              {aiLoading ? "AI radi..." : "Generate AI reply"}
            </button>

            <button
              type="button"
              onClick={saveDraft}
              disabled={loading || saveLoading || !mail}
              className="btn"
              title="Spremi trenutni tekst kao draft"
            >
              {saveLoading ? "Spremam..." : "Spremi draft"}
            </button>

            <button
              type="button"
              onClick={saveResponse}
              disabled={loading || saveLoading || !mail}
              className="btn"
              title="Spremi trenutni tekst kao finalni odgovor"
            >
              {saveLoading ? "Spremam..." : "Spremi odgovor"}
            </button>
          </div>
        </div>

        {/* Poruke */}
        {!loading && aiError ? <p className="errorText">{aiError}</p> : null}
        {!loading && saveError ? <p className="errorText">{saveError}</p> : null}
        {!loading && saveInfo ? <p style={{ color: "#1b5a2f" }}>{saveInfo}</p> : null}

        <h2 className="detailTitle">Detalji maila</h2>

        {loading && <p>Učitavanje...</p>}
        {!loading && error && <p className="errorText">{error}</p>}

        {!loading && !error && mail && (
          <div className="detailCard">
            <div className="metaGrid">
              <div className="metaLabel">ID</div>
              <div className="metaValue">{mail.id}</div>

              <div className="metaLabel">Naslov</div>
              <div className="metaValue">{subject}</div>

              <div className="metaLabel">Pošiljatelj</div>
              <div className="metaValue">{mail.sender_email || "—"}</div>

              <div className="metaLabel">Primatelj</div>
              <div className="metaValue">{recipient}</div>

              <div className="metaLabel">Primljeno</div>
              <div className="metaValue">{formatDateTime(mail.received_at)}</div>

              <div className="metaLabel">Status</div>
              <div className="metaValue">
                <span className={getStatusBadgeClass(mail.status)}>
                  {(mail.status || "—").replaceAll("_", " ")}
                </span>
              </div>

              <div className="metaLabel">Prioritet</div>
              <div className="metaValue">
                <span className={getPriorityBadgeClass(mail.priority)}>
                  {(mail.priority || "—").replaceAll("_", " ")}
                </span>
              </div>

              <div className="metaLabel">AI kategorija</div>
              <div className="metaValue">
                <span className={`badge badge--ai-${aiCategory}`}>{aiCategoryLabel}</span>
              </div>

              <div className="metaLabel">AI confidence</div>
              <div className="metaValue">{formatConfidence(mail.ai_confidence)}</div>

              <div className="metaLabel">AI risk</div>
              <div className="metaValue">{mail.ai_risk ?? "—"}</div>

              <div className="metaLabel">AI allowed response</div>
              <div className="metaValue">{aiAllowedResponseLabel}</div>
            </div>

            <div className="mailSection">
              <div className="mailSectionTitle">Tekst</div>
              <div className="mailBox">{mail.body || "—"}</div>
            </div>

            <div className="mailSection">
              <div className="mailSectionTitle">AI sažetak</div>
              <div className="mailBox">{mail.ai_summary || "—"}</div>
            </div>

            <div className="mailSection">
              <div className="mailSectionTitle">Predloženi odgovor (AI)</div>

              {/* Editor: user uređuje odgovor */}
              <textarea
                className="mailBox"
                style={{ width: "100%", minHeight: 180, resize: "vertical" }}
                value={replyText}
                onChange={(e) => setReplyText(e.target.value)}
                placeholder="AI prijedlog će se pojaviti ovdje. Tekst je moguće urediti pa spremiti kao draft ili odgovor."
              />
            </div>

            <div className="mailSection">
              <div className="mailSectionTitle">Odgovor</div>
              <div className="mailBox">{mail.response || "—"}</div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
