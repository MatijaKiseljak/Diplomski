// AppShell.jsx
// Layout wrapper za cijelu aplikaciju (sidebar + glavni sadržaj)

import { Link, useLocation, Outlet } from "react-router-dom";

/**
 * AppShell = layout wrapper.
 * Lijevo: sidebar (filteri/folderi)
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
   * Čitanje query stringa
   */
  const params = new URLSearchParams(location.search);

  /**
   * Iz query stringa čitamo parametre koje koristimo u sidebaru.
   * - status: new | in_progress | closed | spam
   * - folder: drafts | sent
   */
  const status = (params.get("status") || "").toLowerCase();
  const folder = (params.get("folder") || "").toLowerCase();

  /**
   * Helper za className sidebar linkova.
   */
  const itemClass = (isActive) => `sidebarItem${isActive ? " active" : ""}`;

  /**
   * Sidebar aktivan samo kad smo na listi "/emails".
   * Ako si na "/emails/16", ne želimo da sidebar stavke budu aktivne
   * (osim ako kasnije ne odlučiš drugačije).
   */
  const onEmailList = location.pathname === "/emails";

  /**
   * Default Inbox active ponašanje:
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
  const closedActive = onEmailList && !folder && status === "closed";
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

          {/* Closed (priprema) */}
          <Link to="/emails?status=closed" className={itemClass(closedActive)}>
            Closed
          </Link>

          {/* Spam (priprema) */}
          <Link to="/emails?status=spam" className={itemClass(spamActive)}>
            Spam
          </Link>

          {/* Drafts (folder) - priprema */}
          <Link
            to="/emails?folder=drafts"
            className={itemClass(draftsActive)}
          >
            Drafts
          </Link>

          {/* Sent (folder) - priprema */}
          <Link to="/emails?folder=sent" className={itemClass(sentActive)}>
            Sent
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
