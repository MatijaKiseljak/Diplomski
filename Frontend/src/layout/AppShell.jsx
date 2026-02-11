// AppShell.jsx
// Layout wrapper za cijelu aplikaciju (sidebar + glavni sadržaj)

import { Link, useLocation, Outlet } from "react-router-dom";

/**
 * AppShell = layout wrapper.
 * Lijevo: sidebar (folderi/statusi)
 * Desno: <Outlet /> (trenutna stranica / ruta)
 */
export default function AppShell() {
  /**
   * useLocation() vraća objekt lokacije.
   * - location.pathname: npr. "/emails" ili "/emails/16"
   * - location.search: npr. "?status=in_progress&ai=order_status"
   */
  const location = useLocation();

  /**
   * Parsiranje query stringa (npr. status, folder, ai...)
   */
  const params = new URLSearchParams(location.search);

  /**
   * Iz query stringa čitamo parametre koje koristimo u sidebaru.
   * - status: new | in_progress | done | spam
   * - folder: drafts | sent
   *
   * Napomena: backend status za "zatvoreno" je DONE (ne "closed").
   */
  const status = (params.get("status") || "").toLowerCase();
  const folder = (params.get("folder") || "").toLowerCase();

  /**
   * Helper za className sidebar linkova.
   */
  const itemClass = (isActive) => `sidebarItem${isActive ? " active" : ""}`;

  /**
   * Sidebar "active" logika za email vrijedi samo kad smo na listi "/emails".
   * Ako si na "/emails/16", ne želimo da sidebar stavke budu aktivne
   * (osim ako kasnije ne odlučiš drugačije).
   */
  const onEmailList = location.pathname === "/emails";

  /**
   * Marketing route
   */
  const onMarketing = location.pathname === "/marketing";

  /**
   * Default Inbox ponašanje:
   * Ako smo na "/emails" i nema ni status ni folder u URL-u,
   * tretiramo kao Inbox (New).
   */
  const isDefaultInbox = onEmailList && !status && !folder;

  /**
   * Aktivna stanja stavki.
   * Folder ima prednost nad statusom (ako je folder postavljen, status ignoriramo).
   */
  const inboxActive =
    onEmailList && !folder && (status === "new" || isDefaultInbox);

  const inProgressActive = onEmailList && !folder && status === "in_progress";

  // Zatvoreno = DONE (backend)
  const doneActive = onEmailList && !folder && status === "done";

  const spamActive = onEmailList && !folder && status === "spam";

  const draftsActive = onEmailList && folder === "drafts";
  const sentActive = onEmailList && folder === "sent";

  return (
    <div className="appShell">
      {/* Sidebar (lijeva kolona) */}
      <aside className="sidebar">
        <div className="sidebarTitle">AI Mail Assistant</div>

        <nav className="sidebarNav">
          {/* Inbox = status=new (ili default kad nema parametara) */}
          <Link to="/emails?status=new" className={itemClass(inboxActive)}>
            Inbox (New)
          </Link>

          {/* In progress = status=in_progress */}
          <Link
            to="/emails?status=in_progress"
            className={itemClass(inProgressActive)}
          >
            In progress
          </Link>

          {/* Closed = status=done (backend) */}
          <Link to="/emails?status=done" className={itemClass(doneActive)}>
            Closed
          </Link>

          {/* Spam = status=spam */}
          <Link to="/emails?status=spam" className={itemClass(spamActive)}>
            Spam
          </Link>

          {/* Drafts (folder) -> InboxPage fetcha /emails?has_draft=1 */}
          <Link to="/emails?folder=drafts" className={itemClass(draftsActive)}>
            Drafts
          </Link>

          {/* Sent (folder) - još nema backend endpoint/filter (za kasnije) */}
          <Link to="/emails?folder=sent" className={itemClass(sentActive)}>
            Sent
          </Link>

          {/* Divider (opcionalno, ako ti CSS nema ništa specijalno, ovo je safe) */}
          <div style={{ margin: "12px 0", borderTop: "1px solid rgba(255,255,255,0.08)" }} />

          {/* Marketing */}
          <Link to="/marketing" className={itemClass(onMarketing)}>
            Marketing
          </Link>
        </nav>
      </aside>

      {/* Main content (desna kolona) */}
      <main className="mainContent">
        <Outlet />
      </main>
    </div>
  );
}
