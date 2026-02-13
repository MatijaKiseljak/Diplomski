// src/components/analytics/BreakdownPanel.jsx

function TopList({ title, items = [] }) {
  return (
    <div className="a-miniCard">
      <div className="a-miniCard__title">{title}</div>

      {!items?.length ? (
        <div className="a-muted">—</div>
      ) : (
        <div className="a-miniList">
          {items.slice(0, 5).map((x, idx) => (
            <div key={idx} className="a-miniRow">
              <span className="a-miniKey">{String(x.value ?? "—")}</span>
              <span className="a-miniVal">{String(x.count ?? "—")}</span>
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


