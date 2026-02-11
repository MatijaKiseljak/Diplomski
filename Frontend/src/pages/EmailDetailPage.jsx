// EmailDetailPage.jsx
// Stranica za prikaz detalja jednog maila (ruta: /emails/:id)
//
// Fokus:
// - Generate AI reply (POST /api/ai/analyze-email/)
// - Save draft (POST /api/emails/{id}/save-draft/)
// - Autosave drafta (debounce)
// - Save response (PATCH /api/emails/{id}/) -> sprema finalni odgovor (bez slanja)
// - Send reply (POST /api/emails/{id}/send-reply/) -> simulacija slanja + DONE
// - Close ticket (POST /api/emails/{id}/close/) -> ručno zatvaranje + DONE

import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import "../App.css";

const API_BASE_URL = "http://127.0.0.1:8000/api";

// Mapiranja AI kategorija na label-e za prikaz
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

// Helper za formatiranje datuma (fallback: vraća original)
function formatDateTime(value) {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return d.toLocaleString("hr-HR");
}

// Helper za prikaz AI confidence-a (2 decimale)
function formatConfidence(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return n.toFixed(2);
}

export default function EmailDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  // Mail objekt (dohvaćen s backenda)
  const [mail, setMail] = useState(null);

  // Opći load/error za dohvat maila
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // AI generate states
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");

  // Editor state (textarea)
  const [replyText, setReplyText] = useState("");

  // Save states (ručni save draft + save response)
  const [saveLoading, setSaveLoading] = useState(false);
  const [saveError, setSaveError] = useState("");
  const [saveInfo, setSaveInfo] = useState("");

  // Send/Close states (odvojeno od saveLoading da UI bude čišći)
  const [actionLoading, setActionLoading] = useState(false);
  const [actionError, setActionError] = useState("");
  const [actionInfo, setActionInfo] = useState("");

  // Autosave state
  const [autoSaveInfo, setAutoSaveInfo] = useState("");
  const autoSaveTimerRef = useRef(null);
  const skipNextAutosaveRef = useRef(false);

  // ==========================
  // 1) Dohvat maila (GET /emails/{id}/)
  // ==========================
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
        // 1) draft_reply (userov rad)
        // 2) ai_suggested_reply (AI prijedlog)
        // 3) response (final odgovor)
        // 4) prazno
        const initial =
          (data?.draft_reply || "").trim() ||
          (data?.ai_suggested_reply || "").trim() ||
          (data?.response || "").trim() ||
          "";

        skipNextAutosaveRef.current = true;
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

  // ==========================
  // 2) Derived values (badge labeli)
  // ==========================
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
    if (v === "done") return "badge badge--status-closed"; // backend "done" mapiramo na CSS closed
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

  // Helper: PATCH email (za općenita polja i "save response")
  const patchEmail = async (payload) => {
    const res = await fetch(`${API_BASE_URL}/emails/${id}/`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data?.detail || `Greška pri spremanju (${res.status}).`);
    }
    return data;
  };

  // Helper: POST save draft
  const postSaveDraft = async (draftText) => {
    const res = await fetch(`${API_BASE_URL}/emails/${id}/save-draft/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ draft_reply: draftText }),
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const msg =
        data?.draft_reply?.[0] ||
        data?.detail ||
        `Greška pri spremanju drafta (${res.status}).`;
      throw new Error(msg);
    }
    return data;
  };

  // Helper: POST send-reply
  const postSendReply = async () => {
    const res = await fetch(`${API_BASE_URL}/emails/${id}/send-reply/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const msg = data?.detail || data?.draft_reply || `Greška pri slanju (${res.status}).`;
      throw new Error(typeof msg === "string" ? msg : "Greška pri slanju.");
    }
    return data;
  };

  // Helper: POST close ticket
  const postCloseTicket = async () => {
    const res = await fetch(`${API_BASE_URL}/emails/${id}/close/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const msg = data?.detail || `Greška pri zatvaranju (${res.status}).`;
      throw new Error(msg);
    }
    return data;
  };

  // Helper: POST reopen ticket (DONE -> IN_PROGRESS ili NEW po backend logici)
  const postReopenTicket = async (mode = null) => {
    const res = await fetch(`${API_BASE_URL}/emails/${id}/reopen/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(mode ? { mode } : {}),
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const msg = data?.detail || `Greška pri reopen (${res.status}).`;
      throw new Error(msg);
    }
    return data;
  };

  // ==========================
  // 3) Generate AI
  // ==========================
  const generateAI = async () => {
    if (!mail?.id) return;

    setAiLoading(true);
    setAiError("");
    setSaveInfo("");
    setActionInfo("");

    try {
      const res = await fetch(`${API_BASE_URL}/ai/analyze-email/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email_id: mail.id }),
      });

      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data?.detail || data?.error || "Greška pri AI analizi.");
      }

      // Osvježi AI polja u mail state-u
      setMail((prev) => ({
        ...prev,
        ai_summary: data.ai_summary ?? prev?.ai_summary,
        ai_suggested_reply: data.ai_suggested_reply ?? prev?.ai_suggested_reply,
      }));

      // Ako u bazi nema drafta, a AI je dao prijedlog, popuni editor
      const hasDraft = ((mail?.draft_reply || "").trim() !== "");
      if (!hasDraft && (data.ai_suggested_reply || "").trim()) {
        skipNextAutosaveRef.current = true;
        setReplyText(data.ai_suggested_reply);
      }
    } catch (err) {
      setAiError(err.message || "Nepoznata greška.");
    } finally {
      setAiLoading(false);
    }
  };

  // ==========================
  // 4) Ručni "Spremi draft"
  // ==========================
  const saveDraft = async () => {
    if (!mail?.id) return;

    setSaveLoading(true);
    setSaveError("");
    setSaveInfo("");

    try {
      const updated = await postSaveDraft(replyText);
      setMail(updated);

      setSaveInfo("Draft je spremljen.");
      window.setTimeout(() => setSaveInfo(""), 1500);
    } catch (err) {
      setSaveError(err.message || "Nepoznata greška.");
    } finally {
      setSaveLoading(false);
    }
  };

  // ==========================
  // 5) Spremi final odgovor (bez slanja)
  // ==========================
  const saveResponse = async () => {
    if (!mail?.id) return;

    setSaveLoading(true);
    setSaveError("");
    setSaveInfo("");

    try {
      // Spremamo trenutni tekst u "response".
      // Status ne mijenjamo ovdje (send-reply/close to rade), da logika ostane čista.
      const updated = await patchEmail({
        response: replyText,
      });

      setMail(updated);
      setSaveInfo("Odgovor je spremljen (bez slanja).");
      window.setTimeout(() => setSaveInfo(""), 1500);
    } catch (err) {
      setSaveError(err.message || "Nepoznata greška.");
    } finally {
      setSaveLoading(false);
    }
  };

  // ==========================
  // 6) Send reply (simulacija slanja + DONE)
  // ==========================
  const sendReply = async () => {
    if (!mail?.id) return;

    setActionLoading(true);
    setActionError("");
    setActionInfo("");

    try {
      // Bitno: backend koristi Email.draft_reply.
      // Ako user još nije spremio draft, spremi ga prije slanja (da backend ima što poslati).
      const draftInDb = (mail?.draft_reply || "").trim();
      const editorHasText = (replyText || "").trim();

      if (!draftInDb && editorHasText) {
        const updatedDraft = await postSaveDraft(replyText);
        setMail(updatedDraft);
      }

      const updated = await postSendReply();
      setMail(updated);
      navigate("/emails?status=done");

      // Editor postavi na response (čisto UX)
      skipNextAutosaveRef.current = true;
      setReplyText(updated.response || "");
      navigate("/emails?folder=sent");
      
      setActionInfo("Odgovor je poslan (simulacija) i ticket je zatvoren.");
      window.setTimeout(() => setActionInfo(""), 2000);
    } catch (err) {
      setActionError(err.message || "Nepoznata greška.");
    } finally {
      setActionLoading(false);
    }
  };

  // ==========================
  // 7) Close ticket (ručno zatvaranje + DONE)
  // ==========================
  const closeTicket = async () => {
    if (!mail?.id) return;

    setActionLoading(true);
    setActionError("");
    setActionInfo("");

    try {
      const updated = await postCloseTicket();
      setMail(updated);

      setActionInfo("Ticket je ručno zatvoren.");
      window.setTimeout(() => setActionInfo(""), 1500);
    } catch (err) {
      setActionError(err.message || "Nepoznata greška.");
    } finally {
      setActionLoading(false);
    }
  };

  // ==========================
  // 7b) Reopen ticket (DONE -> IN_PROGRESS/NEW)
  // ==========================
  const reopenTicket = async () => {
    if (!mail?.id) return;

    setActionLoading(true);
    setActionError("");
    setActionInfo("");

    try {
      // default: pametna backend logika (draft? => in_progress, inače new)
      const updated = await postReopenTicket();
      setMail(updated);

      // UX: nakon reopen-a, vrati fokus na editor.
      // Ako nema drafta u bazi, a editor ima nešto (npr. response), user može krenuti pisati draft.
      setActionInfo("Ticket je ponovno otvoren.");
      window.setTimeout(() => setActionInfo(""), 1500);

      // (Opcionalno) automatski prebaci usera na listu In progress:
      // navigate("/emails?status=in_progress");
    } catch (err) {
      setActionError(err.message || "Nepoznata greška.");
    } finally {
      setActionLoading(false);
    }
  };

  // ==========================
  // 8) Dirty logika
  // ==========================
  const originalDraft = mail?.draft_reply ?? "";
  const isDraftDirty = (replyText || "") !== (originalDraft || "");

  // ==========================
  // 9) Autosave drafta (debounce) - nakon 2.5s bez tipkanja
  // ==========================
  useEffect(() => {
    if (!mail?.id) return;

    if (skipNextAutosaveRef.current) {
      skipNextAutosaveRef.current = false;
      return;
    }

    if (!isDraftDirty || saveLoading || actionLoading) return;

    if (autoSaveTimerRef.current) {
      clearTimeout(autoSaveTimerRef.current);
    }

    autoSaveTimerRef.current = setTimeout(async () => {
      try {
        setAutoSaveInfo("Autosave...");

        const updated = await postSaveDraft(replyText);
        setMail(updated);

        setAutoSaveInfo("Autosave spremljen.");
        window.setTimeout(() => setAutoSaveInfo(""), 900);
      } catch {
        setAutoSaveInfo("Autosave nije uspio.");
        window.setTimeout(() => setAutoSaveInfo(""), 1200);
      }
    }, 2500);

    return () => {
      if (autoSaveTimerRef.current) clearTimeout(autoSaveTimerRef.current);
    };
  }, [replyText, mail?.id, isDraftDirty, saveLoading, actionLoading]);

  // Derived flags za UI disable
  const isDone = (mail?.status || "").toLowerCase() === "done";
  const isSpam = (mail?.status || "").toLowerCase() === "spam";

  return (
    <div className="page">
      <div className="contentWrap">
        <div className="detailHeader">
          <div className="detailHeaderLeft">
            {/* Navigacija natrag */}
            <button type="button" onClick={() => navigate(-1)} disabled={loading} className="btn">
              Nazad
            </button>

            {/* AI generiranje */}
            <button
              type="button"
              onClick={generateAI}
              disabled={loading || aiLoading || !mail || isSpam}
              className="btn"
              title="Generiraj AI sažetak i predloženi odgovor"
            >
              {aiLoading ? "AI radi..." : "Generate AI reply"}
            </button>

            {/* Ručno spremanje drafta */}
            <button
              type="button"
              onClick={saveDraft}
              disabled={loading || saveLoading || actionLoading || !mail || !isDraftDirty || isDone || isSpam}
              className="btn"
              title="Spremi trenutni tekst kao draft"
            >
              {saveLoading ? "Spremam..." : "Spremi draft"}
            </button>

            {/* Spremi response (bez slanja) */}
            <button
              type="button"
              onClick={saveResponse}
              disabled={loading || saveLoading || actionLoading || !mail || isSpam}
              className="btn"
              title="Spremi trenutni tekst kao finalni odgovor (bez slanja)"
            >
              {saveLoading ? "Spremam..." : "Spremi odgovor"}
            </button>

            {/* SEND REPLY (simulacija slanja) */}
            <button
              type="button"
              onClick={sendReply}
              disabled={loading || saveLoading || actionLoading || !mail || isDone || isSpam}
              className="btn btn--primary"
              title="Pošalji odgovor (simulacija) i zatvori ticket"
            >
              {actionLoading ? "Šaljem..." : "Send reply"}
            </button>

            {/* CLOSE TICKET */}
            <button
              type="button"
              onClick={closeTicket}
              disabled={loading || saveLoading || actionLoading || !mail || isDone || isSpam}
              className="btn"
              title="Ručno zatvori ticket (bez slanja)"
            >
              {actionLoading ? "Zatvaram..." : "Close ticket"}
            </button>



            {/* REOPEN (samo kad je DONE) */}
            {isDone ? (
              <button
                type="button"
                onClick={reopenTicket}
                disabled={loading || saveLoading || actionLoading || !mail || isSpam}
                className="btn"
                title="Ponovno otvori ticket"
              >
                {actionLoading ? "Otvaram..." : "Reopen"}
              </button>
            ) : null}
          </div>
        </div>

        {/* Poruke / greške */}
        {!loading && aiError ? <p className="errorText">{aiError}</p> : null}
        {!loading && saveError ? <p className="errorText">{saveError}</p> : null}
        {!loading && actionError ? <p className="errorText">{actionError}</p> : null}

        {!loading && saveInfo ? <p style={{ color: "#1b5a2f" }}>{saveInfo}</p> : null}
        {!loading && actionInfo ? <p style={{ color: "#1b5a2f" }}>{actionInfo}</p> : null}
        {!loading && autoSaveInfo ? <p style={{ color: "#3b3b3b" }}>{autoSaveInfo}</p> : null}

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

              <div className="metaLabel">Draft status</div>
              <div className="metaValue">{isDraftDirty ? "Nije spremljeno" : "Spremljeno"}</div>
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
              <div className="mailSectionTitle">Draft / AI predloženi odgovor</div>

              <textarea
                className="mailBox"
                style={{ width: "100%", minHeight: 180, resize: "vertical" }}
                value={replyText}
                onChange={(e) => setReplyText(e.target.value)}
                placeholder="AI prijedlog će se pojaviti ovdje. Tekst je moguće urediti pa spremiti kao draft ili odgovor."
                disabled={isDone || isSpam}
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
