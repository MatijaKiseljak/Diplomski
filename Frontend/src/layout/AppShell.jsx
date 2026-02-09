// AppShell = “okvir aplikacije” (sidebar + main content)
// Koristi se da sve stranice izgledaju konzistentno
// (sidebar lijevo + glavni sadržaj desno).
// children = bilo koja stranica koju želimo prikazati u "main" dijelu.
export default function AppShell({ children }) {
  return (
    <div className="appShell">
      {/* Sidebar (lijeva kolona) */}
      <aside className="sidebar">
        {/* Logo / naziv aplikacije */}
        <div className="sidebarTitle">AI Mail Assistant</div>

        {/* Navigacija (za sad obični linkovi; kasnije može Link/NavLink) */}
        <nav className="sidebarNav">
          <a className="sidebarItem active" href="/emails">Inbox</a>
          <a className="sidebarItem" href="/emails">Closed</a>
          <a className="sidebarItem" href="/emails">Drafts</a>
          <a className="sidebarItem" href="/emails">Sent</a>
        </nav>
      </aside>

      {/* Main content (desna kolona) */}
      <main className="mainContent">
        {children}
      </main>
    </div>
  );
}
