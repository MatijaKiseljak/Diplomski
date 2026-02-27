import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import "./App.css";

import InboxPage from "./pages/InboxPage";
import EmailDetailPage from "./pages/EmailDetailPage";
import AppShell from "./layout/AppShell";
import MarketingPage from "./pages/MarketingPage";
import AnalyticsPage from "./pages/AnalyticsPage";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Redirect / -> /emails */}
        <Route path="/" element={<Navigate to="/emails" replace />} />

        {/* Layout route (AppShell wrapper) */}
        <Route element={<AppShell />}>
          {/* Inbox */}
          <Route path="emails" element={<InboxPage />} />
          <Route path="emails/:id" element={<EmailDetailPage />} />

          {/* Marketing */}
          <Route path="marketing" element={<MarketingPage />} />

          {/* Analytics (SADA UNUTAR AppShell-a) */}
          <Route path="analytics" element={<AnalyticsPage />} />
        </Route>

        {/* Fallback */}
        <Route path="*" element={<Navigate to="/emails" replace />} />
      </Routes>
    </BrowserRouter>
  );
}