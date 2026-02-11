// src/components/analytics/SignalsPanel.jsx

function strengthLabel(v) {
  if (typeof v !== "number") return "—";
  if (v >= 0.8) return "High";
  if (v >= 0.4) return "Medium";
  return "Low";
}

export default function SignalsPanel({ signals = [], loading }) {
  return (
    <div className="a-card">
      <div className="a-card__head a-card__head--row">
        <div className="a-card__title">Signals</div>
        <div className="a-muted">{signals?.length ? `${signals.length} active` : "—"}</div>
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
        <div className="a-signalList">
          {signals.map((s, idx) => (
            <div key={idx} className="a-signal">
              <div className="a-signal__top">
                <div className="a-signal__type">{String(s.type || "signal")}</div>
                <div className="a-signal__pill">{strengthLabel(s.strength)}</div>
              </div>
              <div className="a-signal__reason">{String(s.reason || "")}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
