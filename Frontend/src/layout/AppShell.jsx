// src/components/AppShell.jsx
import { Link, useLocation } from "react-router-dom";

/**
 * AppShell = layout wrapper za cijelu aplikaciju.
 * - Lijevo: sidebar (filteri/folderi)
 * - Desno: glavni sadržaj (children) koji renderaju rute
 */
export default function AppShell({ children }) {
  /**
   * useLocation() daje trenutni URL (pathname + search).
   * Primjer:
   * - pathname: "/emails"
   * - search: "?status=new"
   */
  const location = useLocation();

  /**
   * Parsiramo query string (npr. status=new)
   */
  const params = new URLSearchParams(location.search);

  /**
   * Čitamo parametre koje koristimo za “active” stanje u sidebaru.
   * - status: new | in_progress | closed | spam (kasnije)
   * - folder: drafts | sent (kasnije)
   */
  const status = (params.get("status") || "").toLowerCase();
  const folder = (params.get("folder") || "").toLowerCase();

  /**
   * Helper koji vrati className za sidebar item:
   * - uvijek ima "sidebarItem"
   * - doda "active" ako je uvjet ispunjen
   */
  const itemClass = (isActive) => `sidebarItem${isActive ? " active" : ""}`;

  return (
    <div className="appShell">
      {/* Sidebar (lijeva kolona) */}
      <aside className="sidebar">
        {/* Naziv aplikacije / brand */}
        <div className="sidebarTitle">AI Mail Assistant</div>

        {/* Navigacija / filteri */}
        <nav className="sidebarNav">
          {/*
            Link (ne NavLink):
            - Link radi SPA navigaciju (bez refresh-a)
            - "active" ćemo sami izračunati jer query string nije dio NavLink matcha
          */}

          {/* Inbox = status=new */}
          <Link
            to="/emails?status=new"
            className={itemClass(status === "new" || (!status && !folder))}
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

          {/* Closed (još nema backend status - ostavljamo kao pripremu) */}
          <Link
            to="/emails?status=closed"
            className={itemClass(status === "closed")}
          >
            Closed
          </Link>

          {/* Spam (isto priprema) */}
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
      <main className="mainContent">{children}</main>
    </div>
  );
}
