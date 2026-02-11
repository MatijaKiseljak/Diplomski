// src/components/analytics/TrendsTable.jsx

function formatTs(ts, bucket) {
  if (!ts) return "—";
  const s = String(ts);
  const date = s.slice(0, 10);
  const time = s.slice(11, 16);
  return bucket === "day" ? date : `${date} ${time}`;
}

function sum(rows, key) {
  return rows.reduce((acc, r) => acc + (Number(r?.[key]) || 0), 0);
}

function max(rows, key) {
  return rows.reduce((m, r) => Math.max(m, Number(r?.[key]) || 0), 0);
}

function Sparkline({ values = [] }) {
  const pts = values.map((v) => Number(v) || 0);
  const w = 110;
  const h = 28;
  const pad = 2;

  if (!pts.length) return null;

  const minV = Math.min(...pts);
  const maxV = Math.max(...pts);
  const span = maxV - minV || 1;

  const d = pts
    .map((v, i) => {
      const x = pad + (i * (w - pad * 2)) / Math.max(1, pts.length - 1);
      const y = h - pad - ((v - minV) * (h - pad * 2)) / span;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  return (
    <svg width={w} height={h} className="a-spark" viewBox={`0 0 ${w} ${h}`} aria-hidden="true">
      <polyline points={d} fill="none" stroke="rgba(255,255,255,0.55)" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
    </svg>
  );
}

function StackedBarCell({ generated, approved, maxGenerated }) {
  const g = Number(generated) || 0;
  const a = Number(approved) || 0;
  const m = Number(maxGenerated) || 0;

  const gPct = m > 0 ? Math.round((g / m) * 100) : 0;
  const aPct = g > 0 ? Math.min(100, Math.round((a / g) * 100)) : 0; // approved unutar generated

  return (
    <div className="a-barCell">
      <div className="a-barCell__track">
        <div className="a-barCell__fill" style={{ width: `${gPct}%` }} />
        <div className="a-barCell__fill2" style={{ width: `${Math.round((gPct * aPct) / 100)}%` }} />
      </div>
      <div className="a-barCell__val">{g}</div>
    </div>
  );
}

function TotalsCompareBar({ cur, prev, maxValue }) {
  const c = Number(cur) || 0;
  const p = Number(prev) || 0;
  const m = Number(maxValue) || 0;

  const cPct = m > 0 ? Math.round((c / m) * 100) : 0;
  const pPct = m > 0 ? Math.round((p / m) * 100) : 0;

  return (
    <div className="a-barCell">
      <div className="a-barCell__track">
        {/* ghost prev */}
        <div className="a-barCell__ghost" style={{ width: `${pPct}%` }} />
        {/* current */}
        <div className="a-barCell__fill" style={{ width: `${cPct}%` }} />
      </div>
      <div className="a-barCell__val">{c}</div>
    </div>
  );
}

export default function TrendsTable({ trends = [], bucket, loading, compare = true, totalsPrev = null }) {
  const rows = Array.isArray(trends) ? [...trends] : [];
  rows.sort((a, b) => String(a?.ts || "").localeCompare(String(b?.ts || "")));

  const maxGenerated = max(rows, "generated");

  const totals = {
    generated: sum(rows, "generated"),
    approved: sum(rows, "approved"),
    archived: sum(rows, "archived"),
    suggestions_generated: sum(rows, "suggestions_generated"),
  };
  totals.approval_rate_pct = totals.generated ? Math.round((totals.approved / totals.generated) * 1000) / 10 : 0;

  const sparkGenerated = rows.map((r) => r.generated);
  const sparkApproved = rows.map((r) => r.approved);

  // za totals compare bar max uzmi max(current, prev) da bar ima smisla
  const totalsMax = Math.max(totals.generated || 0, Number(totalsPrev?.generated) || 0, maxGenerated || 0);

  return (
    <div className="a-card">
      <div className="a-card__head a-card__head--row">
        <div className="a-card__title">Trends</div>

        <div className="a-trendsHeadRight">
          <Sparkline values={sparkApproved} />
          <Sparkline values={sparkGenerated} />
          <div className="a-muted">Bucket: {bucket}</div>
        </div>
      </div>

      {loading ? (
        <div className="a-stack">
          <div className="a-skel" />
          <div className="a-skel" />
          <div className="a-skel" />
        </div>
      ) : !rows.length ? (
        <div className="a-muted">No trend data available.</div>
      ) : (
        <div className="a-tableWrap">
          <table className="a-table a-table--sticky">
            <thead>
              <tr>
                <th>Timestamp</th>
                <th>Generated</th>
                <th className="a-td--num">Approved</th>
                <th className="a-td--num">Archived</th>
                <th className="a-td--num">Suggestions</th>
                <th className="a-td--num">Approval %</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row, idx) => (
                <tr key={idx}>
                  <td>{formatTs(row.ts, bucket)}</td>

                  {/* stacked mini bar: generated (base) + approved overlay */}
                  <td>
                    <StackedBarCell generated={row.generated} approved={row.approved} maxGenerated={maxGenerated} />
                  </td>

                  <td className="a-td--num">{row.approved ?? "—"}</td>
                  <td className="a-td--num">{row.archived ?? "—"}</td>
                  <td className="a-td--num">{row.suggestions_generated ?? "—"}</td>
                  <td className="a-td--num">
                    {row.approval_rate_pct ?? "—"}
                    {typeof row.approval_rate_pct === "number" ? "%" : ""}
                  </td>
                </tr>
              ))}

              <tr className="a-tr--total">
                <td>Totals</td>

                <td>
                  {compare && totalsPrev ? (
                    <TotalsCompareBar cur={totals.generated} prev={totalsPrev?.generated} maxValue={totalsMax} />
                  ) : (
                    <div className="a-td--num">{totals.generated}</div>
                  )}
                </td>

                <td className="a-td--num">
                  {totals.approved}
                  {compare && totalsPrev ? <span className="a-prev"> · prev {totalsPrev?.approved ?? 0}</span> : null}
                </td>
                <td className="a-td--num">
                  {totals.archived}
                  {compare && totalsPrev ? <span className="a-prev"> · prev {totalsPrev?.archived ?? 0}</span> : null}
                </td>
                <td className="a-td--num">
                  {totals.suggestions_generated}
                  {compare && totalsPrev ? <span className="a-prev"> · prev {totalsPrev?.suggestions_generated ?? 0}</span> : null}
                </td>
                <td className="a-td--num">
                  {totals.approval_rate_pct}%
                  {compare && totalsPrev ? <span className="a-prev"> · prev {totalsPrev?.approval_rate_pct ?? 0}%</span> : null}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
