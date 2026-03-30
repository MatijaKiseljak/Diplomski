// src/components/analytics/InsightBlock.jsx

function prettyKey(k) {
  const map = {
    generated_change_pct: "Generated Δ%",
    approved_change_pct: "Approved Δ%",
    archived_change_pct: "Archived Δ%",
    approval_rate_pct: "Approval rate",
    approval_rate_change_pct: "Approval rate Δ%",
    generated_from_suggestion_change_pct: "From suggestions Δ%",
    suggestions_generated: "Suggestions",
    top_types: "Top types",
    top_tones: "Top tones",
    top_languages: "Top languages",
  };

  const key = String(k || "").trim();
  if (!key) return "";
  if (map[key]) return map[key];

  // fallback: approval_rate_pct -> Approval rate pct
  return key
    .replaceAll("_", " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

function normalizeItem(item) {
  // ako backend vraća stringove
  if (typeof item === "string") {
    const t = item.trim();
    return { title: t, detail: "", metaKey: "" };
  }

  // ako backend vraća objekte
  const title =
    String(item?.title ?? item?.name ?? item?.headline ?? "").trim() ||
    "—";

  const detail =
    String(item?.detail ?? item?.description ?? item?.text ?? item?.reason ?? "").trim();

  const metaKey =
    String(item?.metric_key ?? item?.key ?? item?.source_key ?? item?.source ?? "").trim();

  return { title, detail, metaKey };
}

export default function InsightBlock({ title, items = [], loading }) {
  return (
    <div className="a-card">
      <div className="a-card__head">
        <div className="a-card__title">{title}</div>
      </div>

      {loading ? (
        <div className="a-stack">
          <div className="a-skel" />
          <div className="a-skel" />
          <div className="a-skel a-skel--short" />
        </div>
      ) : !items?.length ? (
        <div className="a-muted">No items.</div>
      ) : (
        <div className="a-insList">
          {items.slice(0, 6).map((raw, idx) => {
            const it = normalizeItem(raw);
            const meta = prettyKey(it.metaKey);

            return (
              <div key={idx} className="a-insRow">
                <div className="a-insRow__top">
                  <div className="a-insRow__title">{it.title}</div>
                  {meta ? <span className="a-insMeta">{meta}</span> : null}
                </div>

                {it.detail ? (
                  <div className="a-insRow__detail">{it.detail}</div>
                ) : null}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}