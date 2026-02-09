// BrowserRouter daje routing kontekst cijeloj aplikaciji
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import "./App.css";
// Tvoje stranice
import InboxPage from "./pages/InboxPage";
import EmailDetailPage from "./pages/EmailDetailPage";


// AppShell = layout wrapper (sidebar + main)
import AppShell from "./layout/AppShell";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* (opcionalno) ako dođe na "/" preusmjeri na /emails */}
        <Route path="/" element={<Navigate to="/emails" replace />} />

        {/* Inbox lista */}
        <Route
          path="/emails"
          element={
            <AppShell>
              <InboxPage />
            </AppShell>
          }
        />

        {/* Detalj maila */}
        <Route
          path="/emails/:id"
          element={
            <AppShell>
              <EmailDetailPage />
            </AppShell>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}