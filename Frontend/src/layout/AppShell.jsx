// AppShell.jsx
// Layout wrapper za cijelu aplikaciju (sidebar + glavni sadržaj)

import { Link, useLocation, Outlet } from "react-router-dom";

/**
 * AppShell = layout wrapper.
 * Lijevo: sidebar (moduli + statusi)
 * Desno: <Outlet /> (trenutna stranica / ruta)
 */
export default function AppShell() {
  const location = useLocation();
  const params = new URLSearchParams(location.search);

  // Query params za Inbox listu
  const status = (params.get("status") || "").toLowerCase();
  const folder = (params.get("folder") || "").toLowerCase();

  // Helper za className sidebar linkova
  const itemClass = (isActive) => `sidebarItem${isActive ? " active" : ""}`;

  // Inbox "active" logika vrijedi samo kad smo na listi "/emails"
  const onEmailList = location.pathname === "/emails";

  // Marketing / Analytics aktivna stanja (allow sub-routes)
  const onMarketing = location.pathname.startsWith("/marketing");
  const onAnalytics = location.pathname.startsWith("/analytics");

  // Default Inbox ponašanje: /emails bez parametara = New
  const isDefaultInbox = onEmailList && !status && !folder;

  // Aktivna stanja stavki (folder ima prednost nad statusom)
  const inboxNewActive =
    onEmailList && !folder && (status === "new" || isDefaultInbox);

  const inboxInProgressActive = onEmailList && !folder && status === "in_progress";

  // Zatvoreno = DONE (backend)
  const inboxClosedActive = onEmailList && !folder && status === "done";

  const inboxSpamActive = onEmailList && !folder && status === "spam";

  const inboxDraftsActive = onEmailList && folder === "drafts";
  const inboxSentActive = onEmailList && folder === "sent";

  return (
    <div className="appShell">
      {/* Sidebar (lijeva kolona) */}
      <aside className="sidebar">
        <div className="sidebarTitle">AI Mail Assistant</div>

        <nav className="sidebarNav">
          {/* INBOX */}
          <div className="sidebarSectionTitle">Inbox</div>

          <Link to="/emails?status=new" className={itemClass(inboxNewActive)}>
            New
          </Link>

          <Link
            to="/emails?status=in_progress"
            className={itemClass(inboxInProgressActive)}
          >
            In progress
          </Link>

          <Link to="/emails?status=done" className={itemClass(inboxClosedActive)}>
            Closed
          </Link>

          <Link to="/emails?status=spam" className={itemClass(inboxSpamActive)}>
            Spam
          </Link>

          <Link to="/emails?folder=drafts" className={itemClass(inboxDraftsActive)}>
            Drafts
          </Link>

          <Link to="/emails?folder=sent" className={itemClass(inboxSentActive)}>
            Sent
          </Link>

          {/* Divider */}
          <div
            style={{
              margin: "12px 0",
              borderTop: "1px solid rgba(255,255,255,0.08)",
            }}
          />

          {/* MARKETING */}
          <div className="sidebarSectionTitle">Marketing</div>

          <Link to="/marketing" className={itemClass(onMarketing)}>
            Overview
          </Link>

          {/* Divider */}
          <div
            style={{
              margin: "12px 0",
              borderTop: "1px solid rgba(255,255,255,0.08)",
            }}
          />

          {/* ANALYTICS */}
          <div className="sidebarSectionTitle">Analytics</div>

          <Link to="/analytics" className={itemClass(onAnalytics)}>
            Overview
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