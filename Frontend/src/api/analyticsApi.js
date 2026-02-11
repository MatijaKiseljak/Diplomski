// src/api/analyticsApi.js

const BASE = ""; // ako ti backend ide kroz proxy: "" ; ako ide direktno: "http://127.0.0.1:8000"

async function apiFetch(path, { signal, method = "GET", body } = {}) {
  const res = await fetch(`${BASE}${path}`, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
    signal,
    credentials: "include", // ako koristiš session auth; ako ne koristiš, može i van
  });

  let data = null;
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) {
    data = await res.json();
  } else {
    const text = await res.text();
    data = { detail: text };
  }

  if (!res.ok) {
    const msg = data?.detail || data?.message || `HTTP ${res.status}`;
    throw new Error(msg);
  }

  return data;
}

export function getDashboard({ range = "30d", bucket = "day", signal } = {}) {
  return apiFetch(`/api/analytics/dashboard/?range=${range}&bucket=${bucket}`, { signal });
}
export function generateInsight({ range = "30d" } = {}) {
  return apiFetch(`/api/analytics/insights/generate/?range=${range}`, { method: "POST" });
}

export function getLatestInsight({ range = "30d" } = {}) {
  return apiFetch(`/api/analytics/insights/latest/?range=${range}`);
}
