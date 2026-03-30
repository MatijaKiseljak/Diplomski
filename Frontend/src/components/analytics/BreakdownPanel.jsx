// src/components/analytics/BreakdownPanel.jsx
import React from "react";

function normalizeItem(x) {
  // očekujemo { value: "email", count: 6 } ili { key: "email", count: 6 } ili ["email", 6]
  if (!x) return { label: "—", count: "—" };

  if (Array.isArray(x)) {
    const [label, count] = x;
    return { label: String(label ?? "—"), count: String(count ?? "—") };
  }

  const rawLabel = x.value ?? x.key ?? x.name ?? x.label ?? "—";
  const rawCount = x.count ?? x.total ?? x.n ?? x.value_count ?? x.freq ?? "—";

  // Ako backend slučajno pošalje "email6" kao jedan string, pokušaj rastaviti:
  // npr. "email6" -> "email" + "6"
  if (typeof rawLabel === "string") {
    const m = rawLabel.match(/^(.+?)(\d+)$/);
    if (m && (rawCount === "—" || rawCount === null || rawCount === undefined)) {
      return { label: m[1], count: m[2] };
    }
  }

  return { label: String(rawLabel ?? "—"), count: String(rawCount ?? "—") };
}

function TopList({ title, items = [] }) {
  const rows = (items || []).slice(0, 5).map(normalizeItem);

  return (
    <div className="a-miniCard">
      <div className="a-miniCard__title">{title}</div>

      {!rows.length ? (
        <div className="a-muted">—</div>
      ) : (
        <div className="a-miniList">
          {rows.map((r, idx) => (
            <div key={idx} className="a-miniRow">
              <span className="a-miniKey">{r.label}</span>

              {/* count kao badge da nikad ne izgleda "zalijepljeno" */}
              <span className="a-miniCount">{r.count}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function BreakdownPanel({ breakdown, loading }) {
  const topTypes = breakdown?.top_types || [];
  const topTones = breakdown?.top_tones || [];
  const topLangs = breakdown?.top_languages || [];

  return (
    <div className="a-card">
      <div className="a-card__head">
        <div className="a-card__title">Breakdown</div>
      </div>

      {loading ? (
        <div className="a-stack">
          <div className="a-skel" />
          <div className="a-skel" />
          <div className="a-skel a-skel--short" />
        </div>
      ) : (
        <div className="a-breakGrid">
          <TopList title="Top types" items={topTypes} />
          <TopList title="Top tones" items={topTones} />
          <TopList title="Top languages" items={topLangs} />
        </div>
      )}
    </div>
  );
}