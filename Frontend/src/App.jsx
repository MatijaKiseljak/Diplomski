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

        {/* default route: vodi na /emails */}
        <Route path="/" element={<Navigate to="/emails" replace />} />

        {/* filter rute (isti page, različit status) */}
        <Route path="/emails" element={<InboxPage />} />
        <Route path="/emails/in-progress" element={<InboxPage />} />
        <Route path="/emails/closed" element={<InboxPage />} />

        {/* detalj maila */}
        <Route path="/emails/:id" element={<EmailDetailPage />} />

      </Routes>
    </BrowserRouter>
  );
}