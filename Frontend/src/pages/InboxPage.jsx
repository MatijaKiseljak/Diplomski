// React hookovi za state i lifecycle
import { useEffect, useState } from "react";

// Link za navigaciju na detalj maila
import { Link } from "react-router-dom";

// CSS (ako ti treba za stilove)
import "../App.css";

/**
 * InboxPage – lista mailova + header (tabovi + search)
 * Export je DEFAULT -> znači da se import radi bez { } u App.jsx
 */
export default function InboxPage() {
  // mails je stanje koje čuva listu mailova dohvaćenih s API-ja
  const [mails, setMails] = useState([]);

  useEffect(() => {
    // Funkcija koja dohvaća mailove s backenda
    const loadMails = async () => {
      try {
        const res = await fetch("http://127.0.0.1:8000/api/emails/");

        // Ako server vrati npr. 500 ili 404
        if (!res.ok) throw new Error("Server vratio grešku");

        const data = await res.json();
        console.log("MAILS:", data);

        // Spremi listu u state
        setMails(data);
      } catch (error) {
        console.error("Dogodila se greška:", error.message);
      }
    };

    loadMails();
  }, []); // [] znači: pokreni samo jednom (na mount)

  return (
    <div className="inboxPage">
      {/* Header sekcija */}
      <div className="pageHeader">
        <div className="headerLeft">
          <h1 className="pageTitle">Inbox</h1>

          {/* Tabovi su zasad UI-only */}
          <div className="tabs">
            <button className="tab active" type="button">Inbox</button>
            <button className="tab" type="button">Closed</button>
          </div>
        </div>

        <div className="headerRight">
          <input className="searchInput" placeholder="Search..." />
          <button className="iconButton" type="button" title="Filters">⛃</button>
        </div>
      </div>

      {/* Lista mailova */}
      <div className="mailList">
        {mails.map((mail) => (
          <Link key={mail.id} to={`/emails/${mail.id}`} className="mailRowLink">
            <div className="mailRow">
              <div className="mailMain">
                <div className="mailSubject">{mail.subject}</div>
                <div className="mailMeta">
                  Poslao: <span className="mailSender">{mail.sender_email}</span>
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