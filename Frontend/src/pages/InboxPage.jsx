// React hookovi
import { useEffect, useMemo, useState } from "react";

// Router hookovi + Link
import { Link, useLocation } from "react-router-dom";

// CSS
import "../App.css";

/**
 * Mapiranje query parametara u backend status vrijednosti.
 * Backend ti trenutno vraća: "new" i "in_progress".
 * Ostalo je priprema za kasnije (closed/spam).
 */
const STATUS_MAP = {
  new: "new",
  progress: "in_progress",
  in_progress: "in_progress",
  closed: "closed",
  spam: "spam",
};

/**
 * Folder query parametri (za kasnije).
 * Trenutno ne postoji backend logika za drafts/sent, pa će lista biti prazna.
 */
const FOLDER_MAP = {
  drafts: "drafts",
  sent: "sent",
};

export default function InboxPage() {
  // Svi mailovi dohvaćeni s backend-a
  const [mails, setMails] = useState([]);

  // Loading flag da pokažemo "Učitavanje..."
  const [loading, setLoading] = useState(true);

  // ✅ Search state (tekst koji korisnik upisuje u search input)
  const [searchTerm, setSearchTerm] = useState("");

  // Trenutni URL (/emails?status=new ili /emails?folder=drafts)
  const location = useLocation();

  /**
   * Čitamo query parametre iz URL-a.
   * - status (new/in_progress/...)
   * - folder (drafts/sent) -> ima prednost nad statusom
   *
   * useMemo: da ne parsiramo query string na svako renderiranje bez potrebe
   */
  const { statusParam, folderParam } = useMemo(() => {
    const params = new URLSearchParams(location.search);

    // Ako parametar ne postoji, vratimo prazan string (""), pa se dalje radi default logika
    const statusRaw = (params.get("status") || "").toLowerCase();
    const folderRaw = (params.get("folder") || "").toLowerCase();

    return {
      statusParam: statusRaw,
      folderParam: folderRaw,
    };
  }, [location.search]);

  // Normaliziramo vrijednosti preko mapa (ako je query param nepoznat -> null)
  const statusForFilter = STATUS_MAP[statusParam] || null;
  const folderForFilter = FOLDER_MAP[folderParam] || null;

  /**
   * Dohvat mailova (jednom na mount).
   * Kasnije možeš filtrirati na backendu, ali za sada dohvatimo sve pa filtriramo u frontu.
   */
  useEffect(() => {
    const loadMails = async () => {
      try {
        setLoading(true);

        const res = await fetch("http://127.0.0.1:8000/api/emails/");
        if (!res.ok) throw new Error("Server vratio grešku");

        const data = await res.json();
        setMails(data);
      } catch (error) {
        console.error("Dogodila se greška:", error.message);
      } finally {
        setLoading(false);
      }
    };

    loadMails();
  }, []);

  /**
   * Filtriranje mailova = STATUS/FOLDER filter + SEARCH filter
   *
   * Redoslijed:
   * 1) Ako je folder prisutan (drafts/sent) -> trenutno placeholder (nema backend logike)
   * 2) Inače filtriramo po statusu (default = "new")
   * 3) Na kraju filtriramo po searchTerm (subject ili sender_email)
   */
  const filteredMails = useMemo(() => {
    // 1) Folder filter (još nema endpoint/logike) -> listu ostavljamo praznom
    if (folderForFilter) return [];

    // 2) Status filter: ako nema status parametra ili je nepoznat -> default "new"
    const effectiveStatus = statusForFilter || "new";

    // Prvo suzimo listu po statusu
    const byStatus = mails.filter((m) => m.status === effectiveStatus);

    // 3) Search filter:
    // - trim: makne leading/trailing razmake
    // - toLowerCase: case-insensitive pretraga
    const q = searchTerm.trim().toLowerCase();

    // Ako search nije upisan, vrati samo status-filterirane rezultate
    if (!q) return byStatus;

    // Inače filtriraj po subjectu ili sender_email
    return byStatus.filter((m) => {
      const subject = (m.subject || "").toLowerCase();
      const sender = (m.sender_email || "").toLowerCase();

      return subject.includes(q) || sender.includes(q);
    });
  }, [mails, statusForFilter, folderForFilter, searchTerm]);

  /**
   * UX label: korisno za poruke kad je lista prazna.
   * (Da znaš koji filter je aktivan)
   */
  const activeLabel = useMemo(() => {
    if (folderForFilter) return `folder=${folderForFilter}`;
    return `status=${statusForFilter || "new"}`;
  }, [folderForFilter, statusForFilter]);

  return (
    <div className="inboxPage">
      {/* HEADER */}
      <div className="pageHeader">
        <div className="headerLeft">
          <h1 className="pageTitle">Inbox</h1>
        </div>

        <div className="headerRight">
          {/* ✅ Search input je sad kontroliran (value + onChange) */}
          <input
            className="searchInput"
            placeholder="Search subject or sender..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />

          {/* Filter gumb si svjesno maknuo - super za MVP */}
          {/* <button className="iconButton" type="button" title="Filters">⛃</button> */}
        </div>
      </div>

      {/* LOADING / EMPTY STATES */}
      {loading && (
        <div style={{ padding: 16, color: "#666" }}>Učitavanje...</div>
      )}

      {/* Ako korisnik klikne Drafts/Sent u sidebaru, pokaži jasnu poruku */}
      {!loading && folderForFilter && (
        <div style={{ padding: 16, color: "#666" }}>
          Folder <b>{folderForFilter}</b> još nema backend logiku/endpoint, zato je lista prazna.
        </div>
      )}

      {/* Prazno stanje kad nema rezultata nakon status+search filtriranja */}
      {!loading && !folderForFilter && filteredMails.length === 0 && (
        <div style={{ padding: 16, color: "#666" }}>
          Nema mailova za filter: <b>{activeLabel}</b>
          {searchTerm.trim() ? (
            <>
              {" "}
              i search: <b>{searchTerm}</b>
            </>
          ) : null}
        </div>
      )}

      {/* LISTA MAILOVA */}
      <div className="mailList">
        {filteredMails.map((mail) => (
          <Link
            key={mail.id}
            to={`/emails/${mail.id}`}
            className="mailRowLink"
          >
            <div className="mailRow">
              <div className="mailMain">
                <div className="mailSubject">{mail.subject}</div>
                <div className="mailMeta">
                  Poslao:{" "}
                  <span className="mailSender">{mail.sender_email}</span>
                </div>
              </div>

              <div className="mailSide">
                <span className="badge">{mail.status}</span>
                <span className="badge">{mail.priority}</span>
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
