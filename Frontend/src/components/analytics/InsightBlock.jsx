// src/components/analytics/InsightBlock.jsx

function renderItem(item, idx) {
  // backend vraća objekte: { title, detail, metric }
  if (item && typeof item === "object") {
    const title = item.title || `Item ${idx + 1}`;
    const detail = item.detail || "";
    const metric = item.metric || "";

    return (
      <li key={idx} className="a-insItem">
        <div className="a-insTitle">{title}</div>
        {detail ? <div className="a-insDetail">{detail}</div> : null}
        {metric ? <div className="a-insMetric">{metric}</div> : null}
      </li>
    );
  }

  return <li key={idx}>{String(item)}</li>;
}

export default function InsightBlock({
  title,
  items = [],
  loading,
  emptyText = "No items for this selection.",
}) {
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
      ) : items && items.length ? (
        <ul className="a-list a-list--insights">{items.map(renderItem)}</ul>
      ) : (
        <div className="a-muted">{emptyText}</div>
      )}
    </div>
  );
}
