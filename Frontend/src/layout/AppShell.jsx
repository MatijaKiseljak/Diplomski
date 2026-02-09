// AppShell.jsx
// Layout wrapper za cijelu aplikaciju (sidebar + glavni sadržaj)

// Link – SPA navigacija bez refresh-a
// useLocation – čitanje trenutnog URL-a (pathname + query string)
// Outlet – placeholder gdje se rendera child ruta (InboxPage, EmailDetailPage, ...)
import { Link, useLocation, Outlet } from "react-router-dom";

/**
 * AppShell = layout wrapper.
 * Lijevo: sidebar (filteri/folderi)
 * Desno: <Outlet /> (trenutna stranica / ruta)
 *
 * Zašto Outlet?
 * - Jer želimo da AppShell bude "layout route" u App.jsx
 * - Tada ne wrapamo svaku rutu ručno s <AppShell>...</AppShell>
 * - AppShell se rendera jednom, a mijenja se samo sadržaj u <Outlet />
 */
export default function AppShell() {
  /**
   * useLocation() vraća objekt lokacije.
   * Bitno:
   * - location.pathname: npr. "/emails/16"
   * - location.search: npr. "?status=new"
   */
  const location = useLocation();

  /**
   * URLSearchParams je standardni browser API za čitanje query stringa.
   * Primjer:
   * - new URLSearchParams("?status=new").get("status") -> "new"
   */
  const params = new URLSearchParams(location.search);

  /**
   * Iz query stringa čitamo parametre koje koristimo u sidebaru.
   * - status: new | in_progress | closed | spam
   * - folder: drafts | sent
   *
   * toLowerCase() je tu da bude robusno ako netko ručno upiše "NEW" itd.
   */
  const folder = (params.get("folder") || "").toLowerCase();

  /**
   * Helper za className sidebar linkova.
   * - uvijek vraća "sidebarItem"
   * - ako je aktivan, dodaje "active"
   *
   * CSS primjer:
   * .sidebarItem { ... }
   * .sidebarItem.active { ... }
   */
  const itemClass = (isActive) => `sidebarItem${isActive ? " active" : ""}`;

  /**
   * Ovo koristimo za "default active" ponašanje:
   * Ako nema ni status ni folder u URL-u, tretiramo kao Inbox (New).
   */
  // Default Inbox active samo kad smo baš na listi /emails
  const isDefaultInbox = location.pathname === "/emails" && !status && !folder;

  return (
    <div className="appShell">
      {/* Sidebar (lijeva kolona) */}
      <aside className="sidebar">
        {/* Brand / naslov aplikacije */}
        <div className="sidebarTitle">AI Mail Assistant</div>

        {/* Navigacija / filteri */}
        <nav className="sidebarNav">
          {/*
            Koristimo Link (ne NavLink) jer želimo active state računati sami.
            Razlog: tebi je active stanje vezano uz query string (status=...),
            a NavLink defaultno matcha path (pathname), query nije standardno "match".
          */}

          {/* Inbox = status=new (ili default kad nema query parametara) */}
          <Link
            to="/emails?status=new"
            className={itemClass(status === "new" || isDefaultInbox)}
          >
            Inbox (New)
          </Link>

          {/* In progress = status=in_progress */}
          <Link
            to="/emails?status=in_progress"
            className={itemClass(status === "in_progress")}
          >
            In progress
          </Link>

          {/* Closed (priprema) */}
          <Link
            to="/emails?status=closed"
            className={itemClass(status === "closed")}
          >
            Closed
          </Link>

          {/* Spam (priprema) */}
          <Link
            to="/emails?status=spam"
            className={itemClass(status === "spam")}
          >
            Spam
          </Link>

          {/* Drafts (folder) - priprema */}
          <Link
            to="/emails?folder=drafts"
            className={itemClass(folder === "drafts")}
          >
            Drafts
          </Link>

          {/* Sent (folder) - priprema */}
          <Link
            to="/emails?folder=sent"
            className={itemClass(folder === "sent")}
          >
            Sent
          </Link>
        </nav>
      </aside>

      {/* Main content (desna kolona) */}
      <main className="mainContent">
        {/*
          Outlet je mjesto gdje React Router rendera child rutu.

          Primjeri:
          - URL /emails         -> ovdje će se renderati <InboxPage />
          - URL /emails/16      -> ovdje će se renderati <EmailDetailPage />
        */}
        <Outlet />
      </main>
    </div>
  );
}
