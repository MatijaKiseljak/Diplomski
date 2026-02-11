// src/components/analytics/KpiCard.jsx

function isNewFromMeta(meta) {
  if (!meta) return false;
  return String(meta).includes("Prev: 0");
}

function arrowFor(delta) {
  if (typeof delta !== "number") return "";
  if (delta > 0) return "↑";
  if (delta < 0) return "↓";
  return "→";
}

function strengthLabel(v) {
  if (typeof v !== "number") return "Signal";
  if (v >= 0.8) return "High";
  if (v >= 0.4) return "Medium";
  return "Low";
}

export default function KpiCard({
  label,
  value,
  meta,
  loading,
  delta = null,
  deltaLabel = "vs prev",
  signal = null,
  compare = true,
}) {
  const kind =
    typeof delta === "number"
      ? delta > 0
        ? "pos"
        : delta < 0
        ? "neg"
        : "zero"
      : "na";

  const showNew = typeof delta === "number" && delta > 0 && isNewFromMeta(meta);

  const deltaText =
    typeof delta === "number"
      ? showNew
        ? "NEW"
        : `${delta > 0 ? "+" : ""}${delta}`
      : "—";

  const arrow = arrowFor(delta);

  return (
    <div className="a-card a-kpi">
      <div className="a-kpi__top">
        <div className="a-kpi__label">{label}</div>

        {loading ? null : (
          <div className={`a-delta a-delta--${kind}`} title={showNew ? "New vs prev period" : deltaLabel}>
            <span className="a-delta__val">
              {showNew ? "NEW" : (
                <>
                  <span className="a-delta__arr">{arrow}</span>
                  {deltaText}
                </>
              )}
            </span>

            {!showNew && typeof delta === "number" ? <span className="a-delta__lbl">{deltaLabel}</span> : null}
          </div>
        )}
      </div>

      {loading ? <div className="a-skel a-skel--lg" /> : <div className="a-kpi__value">{value}</div>}

      <div className="a-kpi__metaRow">
        {meta && compare ? <div className="a-kpi__meta">{meta}</div> : <div className="a-kpi__meta a-kpi__meta--empty"> </div>}

        {!loading && signal ? (
          <div className="a-sigBadge" title={String(signal?.reason || "")}>
            {strengthLabel(signal?.strength)}
          </div>
        ) : null}
      </div>
    </div>
  );
}
