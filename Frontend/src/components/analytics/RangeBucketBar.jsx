// src/components/analytics/RangeBucketBar.jsx

function fmtShort(iso) {
  if (!iso) return "—";
  const s = String(iso);
  const date = s.slice(0, 10);
  const time = s.slice(11, 16);
  return `${date} ${time}`;
}

export default function RangeBucketBar({
  range,
  bucket,
  compare,
  onCompareChange,
  onRangeChange,
  onBucketChange,
  onRefreshInsight,
  insightLoading,
  pageLoading,
  snapshotCreatedAt,
  insightCreatedAt,
}) {
  const disableSelectors = pageLoading;
  const disableRefresh = pageLoading || insightLoading;

  return (
    <div className="a-bar">
      <div>
        <div className="a-title">Analytics</div>

        <div className="a-subtitle">
          Range: <strong>{range}</strong> · Bucket: <strong>{bucket}</strong>
        </div>

        <div className="a-subtitle" style={{ marginTop: 6 }}>
          Snapshot: <strong>{fmtShort(snapshotCreatedAt)}</strong> · Insight: <strong>{fmtShort(insightCreatedAt)}</strong>
        </div>
      </div>

      <div className="a-bar__right">
        <div className="a-seg" title="Select time range">
          <button
            className={`a-seg__btn ${range === "7d" ? "is-active" : ""}`}
            onClick={() => onRangeChange("7d")}
            disabled={disableSelectors}
          >
            7d
          </button>
          <button
            className={`a-seg__btn ${range === "30d" ? "is-active" : ""}`}
            onClick={() => onRangeChange("30d")}
            disabled={disableSelectors}
          >
            30d
          </button>
        </div>

        <div className="a-seg" title="Select aggregation bucket">
          <button
            className={`a-seg__btn ${bucket === "day" ? "is-active" : ""}`}
            onClick={() => onBucketChange("day")}
            disabled={disableSelectors}
          >
            Day
          </button>
          <button
            className={`a-seg__btn ${bucket === "hour" ? "is-active" : ""}`}
            onClick={() => onBucketChange("hour")}
            disabled={disableSelectors}
          >
            Hour
          </button>
        </div>

        <label className="a-switch" title="Compare with previous period">
          <input
            type="checkbox"
            checked={!!compare}
            onChange={(e) => onCompareChange?.(e.target.checked)}
            disabled={disableSelectors}
          />
          <span className="a-switch__ui" />
          <span className="a-switch__txt">Compare</span>
        </label>

        <button
          className="a-btn"
          onClick={onRefreshInsight}
          disabled={disableRefresh}
          title="Regenerate AI insight for current range"
        >
          {insightLoading ? "Refreshing…" : "Refresh insight"}
        </button>
      </div>
    </div>
  );
}
