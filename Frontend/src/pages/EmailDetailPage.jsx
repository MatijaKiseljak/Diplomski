import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import "../App.css";

const API_BASE_URL = "http://127.0.0.1:8000/api";

export default function EmailDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  // mail: null dok se ne učita
  const [mail, setMail] = useState(null);

  // loading: da možemo prikazati "Učitavanje..." i disable tipke
  const [loading, setLoading] = useState(true);

  // error: string poruka za user-friendly prikaz
  const [error, setError] = useState("");

  useEffect(() => {
    // AbortController sprječava "state update on unmounted component"
    // ako user ode s rute prije nego fetch završi
    const controller = new AbortController();

    async function loadMail() {
      setLoading(true);
      setError("");

      try {
        const res = await fetch(`${API_BASE_URL}/emails/${id}/`, {
          signal: controller.signal,
        });

        if (!res.ok) {
          // 404 je čest slučaj: ne postoji mail s tim ID-em
          if (res.status === 404) {
            throw new Error("Mail nije pronađen (404).");
          }
          throw new Error(`Greška pri dohvaćanju maila (${res.status}).`);
        }

        const data = await res.json();
        setMail(data);
      } catch (err) {
        // AbortError ignoriramo (to je normalno kad se aborta fetch)
        if (err.name !== "AbortError") {
          setError(err.message || "Nepoznata greška.");
        }
      } finally {
        setLoading(false);
      }
    }

    if (id) loadMail();

    return () => controller.abort();
  }, [id]);

  // Helper: siguran prikaz datuma (ako backend šalje received_at / created_at)
  const formatDateTime = (value) => {
    if (!value) return "—";
    const d = new Date(value);
    if (Number.isNaN(d.getTime())) return value; // fallback ako nije ISO
    return d.toLocaleString("hr-HR");
  };

  // Helper: fallback za subject/title (ovisno kako ti se zove polje u backendu)
  const subject = mail?.subject ?? mail?.title ?? "—";

  return (
    <div className="page">
      <div className="pageHeader">
        <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
          {/* Back: bolje nego Link na hardcoded URL */}
          <button
            type="button"
            onClick={() => navigate(-1)}
            disabled={loading}
            className="btn"
          >
            ← Nazad
          </button>

          {/* Alternativa: povratak na Inbox rutu */}
          <Link to="/" className="btn btnSecondary">
            Lista mailova
          </Link>
        </div>
      </div>

      <h2 style={{ marginTop: 16 }}>Detalji maila</h2>

      {loading && <p>Učitavanje...</p>}
      {!loading && error && <p style={{ color: "crimson" }}>{error}</p>}

      {!loading && !error && mail && (
        <div className="card" style={{ marginTop: 12 }}>
          <p>
            <strong>ID:</strong> {mail.id}
          </p>

          <p>
            <strong>Naslov:</strong> {subject}
          </p>

          <p>
            <strong>Pošiljatelj:</strong> {mail.sender_email || "—"}
          </p>

          <p>
            <strong>Primatelj:</strong> {mail.recipient_email || mail.recepient_email || "—"}
          </p>

          <p>
            <strong>Primljeno:</strong> {formatDateTime(mail.received_at)}
          </p>

          <p>
            <strong>Status:</strong> {mail.status || "—"}
          </p>

          <p>
            <strong>Prioritet:</strong> {mail.priority || "—"}
          </p>

          <hr />

          <p>
            <strong>Tekst:</strong>
          </p>
          <div className="mailBody" style={{ whiteSpace: "pre-wrap" }}>
            {mail.body || "—"}
          </div>

          <hr />

          <p>
            <strong>Odgovor:</strong>
          </p>
          <div className="mailBody" style={{ whiteSpace: "pre-wrap" }}>
            {mail.response || "—"}
          </div>
        </div>
      )}
    </div>
  );
}
