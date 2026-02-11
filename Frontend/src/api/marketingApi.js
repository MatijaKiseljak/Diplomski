const BASE = "http://127.0.0.1:8000";

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  const data = await res.json().catch(() => null);

  if (!res.ok) {
    const msg = data?.detail || data?.message || `HTTP ${res.status}`;
    throw new Error(msg);
  }
  return data;
}

export function marketingSuggest({ language = "hr" } = {}) {
  return request(`/marketing/suggest/`, {
    method: "POST",
    body: JSON.stringify({ language }),
  });
}

export function marketingGenerate(payload) {
  return request(`/marketing/generate/`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function marketingGenerateFromSuggestion(id, payload) {
  return request(`/marketing/${id}/generate_from_suggestion/`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function marketingApprove(id) {
  return request(`/marketing/${id}/approve/`, {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export function marketingList() {
  return request(`/marketing/`, { method: "GET" });
}

export function marketingRetrieve(id) {
  return request(`/marketing/${id}/`, { method: "GET" });
}