// src/components/analytics/KpiCard.jsx

function isPrevZeroFromMeta(meta) {
  if (!meta) return false;
  // meta format: "Prev: 0 · +100.0%" ili samo "Prev: 0"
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

function formatDelta(delta, deltaFormat) {
  if (typeof delta !== "number") return "—";

  // pct_points -> 1 decimal
  if (deltaFormat === "pct_points") {
    const sign = delta > 0 ? "+" : "";
    return `${sign}${delta.toFixed(1)}`;
  }

  // numbers -> integer-ish
  const sign = delta > 0 ? "+" : "";
  // ako želiš formatNumber ovdje, možeš, ali za KPI delta je ok ovako:
  return `${sign}${Math.trunc(delta)}`;
}

export default function KpiCard({
  label,
  value,
  meta,
  loading,
  delta = null,
  deltaLabel = "vs prev",
  deltaFormat = "number", // "number" | "pct_points"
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

  const prevZero = isPrevZeroFromMeta(meta);

  // NEW: samo ako je prev 0 i delta > 0 (tj. pojavilo se u ovom periodu)
  const showNew = typeof delta === "number" && delta > 0 && prevZero;

  // "No change": kad je delta 0 (a nije NEW)
  const showNoChange = typeof delta === "number" && delta === 0 && !showNew;

  const arrow = arrowFor(delta);

  const deltaVal = showNew
    ? "NEW"
    : showNoChange
    ? "No change"
    : formatDelta(delta, deltaFormat);

  const deltaLabelText =
    showNew || showNoChange || typeof delta !== "number"
      ? null
      : deltaFormat === "pct_points"
      ? "pp vs prev"
      : deltaLabel;

  return (
    <div className="a-card a-kpi">
      <div className="a-kpi__top">
        <div className="a-kpi__label">{label}</div>

        {loading ? null : (
          <div
            className={`a-delta a-delta--${kind}`}
            title={showNew ? "New vs prev period" : deltaLabelText || ""}
          >
            <span className="a-delta__val">
              {showNew || showNoChange ? (
                deltaVal
              ) : (
                <>
                  <span className="a-delta__arr">{arrow}</span>
                  {deltaVal}
                  {deltaFormat === "pct_points" ? " pp" : null}
                </>
              )}
            </span>

            {deltaLabelText ? (
              <span className="a-delta__lbl">{deltaLabelText}</span>
            ) : null}
          </div>
        )}
      </div>

      {loading ? (
        <div className="a-skel a-skel--lg" />
      ) : (
        <div className="a-kpi__value">{value}</div>
      )}

      <div className="a-kpi__metaRow">
        {meta && compare ? (
          <div className="a-kpi__meta">{meta}</div>
        ) : (
          <div className="a-kpi__meta a-kpi__meta--empty"> </div>
        )}

        {!loading && signal ? (
          <div className="a-sigBadge" title={String(signal?.reason || "")}>
            {strengthLabel(signal?.strength)}
          </div>
        ) : null}
      </div>
    </div>
  );
}