// src/components/analytics/SignalsPanel.jsx

function strengthLabel(v) {
  if (typeof v !== "number") return "";
  if (v >= 0.8) return "High";
  if (v >= 0.4) return "Medium";
  return "Low";
}

function strengthClass(v) {
  if (typeof v !== "number") return "is-neutral";
  if (v >= 0.8) return "is-high";
  if (v >= 0.4) return "is-med";
  return "is-low";
}

function prettyType(t) {
  const map = {
    content_growth_spike: "Content growth spike",
    approval_bottleneck: "Approval bottleneck",
    ai_suggestions_unused: "AI suggestions unused",
  };
  if (map[t]) return map[t];

  return String(t || "signal")
    .replaceAll("_", " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function SignalsPanel({ signals = [], loading }) {
  const activeCount = Array.isArray(signals) ? signals.length : 0;

  return (
    <div className="a-card">
      <div className="a-card__head a-card__head--row">
        <div className="a-card__title">Signals</div>
        <div className="a-muted">{activeCount ? `${activeCount} active` : "-"}</div>
      </div>

      {loading ? (
        <div className="a-stack">
          <div className="a-skel" />
          <div className="a-skel" />
          <div className="a-skel a-skel--short" />
        </div>
      ) : !signals?.length ? (
        <div className="a-muted">No signals detected.</div>
      ) : (
        <div className="a-signalList2">
          {signals.map((s, idx) => {
            const cls = strengthClass(s?.strength); // is-high / is-med / is-low / is-neutral
            const label = strengthLabel(s?.strength);
            const title = prettyType(s?.type);
            const reason = String(s?.reason || "").trim();

            return (
              <div key={idx} className={`a-signalItem ${cls}`}>
                <div className="a-signalItem__top">
                  <div className="a-signalItem__type">{title}</div>
                  <span className={`a-sev ${cls}`}>{label || "Info"}</span>
                </div>

                <div className={`a-signalItem__reason ${reason ? "" : "a-muted"}`}>
                  {reason || "—"}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}