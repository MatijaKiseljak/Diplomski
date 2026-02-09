// EmailDetailPage.jsx
// Stranica za prikaz detalja jednog maila (ruta: /emails/:id)

import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import "../App.css";

// Baza API-ja (kasnije možeš prebaciti u .env: VITE_API_BASE_URL)
const API_BASE_URL = "http://127.0.0.1:8000/api";

export default function EmailDetailPage() {
  // useParams čita dinamički dio URL-a: /emails/:id
  // primjer: /emails/16 -> id = "16"
  const { id } = useParams();

  // useNavigate omogućava programsku navigaciju (npr. nazad)
  const navigate = useNavigate();

  // mail: držimo objekt maila (null dok ne dođe s backend-a)
  const [mail, setMail] = useState(null);

  // loading: kontrolira prikaz "Učitavanje..." i disable gumbi
  const [loading, setLoading] = useState(true);

  // error: user-friendly poruka greške (string)
  const [error, setError] = useState("");

  useEffect(() => {
    /**
     * AbortController:
     * - Ako user ode s ove stranice prije nego fetch završi,
     *   abortamo request da izbjegnemo warning:
     *   "Can't perform a React state update on an unmounted component"
     */
    const controller = new AbortController();

    /**
     * loadMail:
     * - dohvaća mail s backend-a
     * - postavlja loading i error stanje
     * - sprema rezultat u state (mail)
     */
    async function loadMail() {
      // Svaki put kad id promijeniš (npr. otvoriš drugi mail),
      // resetiramo UI stanje
      setLoading(true);
      setError("");

      try {
        // GET /api/emails/:id/
        const res = await fetch(`${API_BASE_URL}/emails/${id}/`, {
          signal: controller.signal, // vežemo request na AbortController
        });

        // Ako backend vrati 404 ili neki error status
        if (!res.ok) {
          if (res.status === 404) {
            throw new Error("Mail nije pronađen (404).");
          }
          throw new Error(`Greška pri dohvaćanju maila (${res.status}).`);
        }

        // Pretvaramo response u JSON objekt
        const data = await res.json();

        // Spremimo mail u state
        setMail(data);
      } catch (err) {
        // AbortError je normalan kad abortamo request (ne prikazujemo grešku)
        if (err.name !== "AbortError") {
          setError(err.message || "Nepoznata greška.");
        }
      } finally {
        // Bez obzira na rezultat, loading završava
        setLoading(false);
      }
    }

    // Ako imamo id, pokrećemo dohvat
    if (id) loadMail();

    // Cleanup: abortamo request kad komponenta ode van DOM-a ili se id promijeni
    return () => controller.abort();
  }, [id]);

  /**
   * formatDateTime:
   * - siguran prikaz datuma/timestampa iz backend-a
   * - ako backend pošalje null ili prazan string -> "—"
   * - ako nije validan ISO datum -> vrati originalni value
   */
  const formatDateTime = (value) => {
    if (!value) return "—";
    const d = new Date(value);
    if (Number.isNaN(d.getTime())) return value;
    return d.toLocaleString("hr-HR");
  };

  /**
   * subject:
   * - neki backendovi koriste "subject", neki "title"
   * - radimo fallback da UI uvijek pokaže nešto
   */
  const subject = mail?.subject ?? mail?.title ?? "—";

  /**
   * recipient:
   * - kod tebe se ranije pojavilo recepient_email (typo)
   * - zato radimo fallback na oba naziva
   */
  const recipient = mail?.recipient_email ?? mail?.recepient_email ?? "—";




  // Helper: CSS klase za STATUS badge
  const getStatusBadgeClass = (value) => {
    const v = (value || "").toLowerCase();

    if (v === "new") return "badge badge--status-new";
    if (v === "in_progress") return "badge badge--status-progress";
    if (v === "closed") return "badge badge--status-closed";
    if (v === "spam") return "badge badge--status-spam";

    return "badge";
  };

  // Helper: CSS klase za PRIORITY badge
  const getPriorityBadgeClass = (value) => {
    const v = (value || "").toLowerCase();

    if (v === "high") return "badge badge--prio-high";
    if (v === "normal") return "badge badge--prio-normal";
    if (v === "low") return "badge badge--prio-low";

    return "badge";
  };




  return (
    // .page: opći wrapper za page padding i konzistentan layout
    <div className="page">
      {/* .contentWrap: ograničava širinu sadržaja da ne bude preširoko */}
      <div className="contentWrap">
        {/* Header: lijevo gumbi (Nazad / Lista mailova) */}
        <div className="detailHeader">
          <div className="detailHeaderLeft">
            {/* navigate(-1) = browser back (vrati na prethodnu stranicu) */}
            <button
              type="button"
              onClick={() => navigate(-1)}
              disabled={loading}
              className="btn"
            >
              ← Nazad
            </button>

            {/* Direktan povratak na inbox listu */}
            <Link to="/emails" className="btn btnSecondary">
              Lista mailova
            </Link>
          </div>
        </div>

        <h2 className="detailTitle">Detalji maila</h2>

        {/* Loading stanje */}
        {loading && <p>Učitavanje...</p>}

        {/* Error stanje */}
        {!loading && error && <p className="errorText">{error}</p>}

        {/* Prikaz maila (tek kad imamo mail i nema greške) */}
        {!loading && !error && mail && (
          <div className="detailCard">
            {/* META GRID: uredan prikaz label/value kao "detalji" */}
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
            </div>

            {/* Sekcija: Tekst maila */}
            <div className="mailSection">
              <div className="mailSectionTitle">Tekst</div>
              <div className="mailBox">{mail.body || "—"}</div>
            </div>

            {/* Sekcija: Odgovor */}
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
