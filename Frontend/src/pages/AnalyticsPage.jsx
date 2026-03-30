// src/pages/AnalyticsPage.jsx
import { useEffect, useMemo, useRef, useState } from "react";
import "../App.css";

import { generateInsight, getDashboard, getLatestInsight } from "../api/analyticsApi";
import { formatNumber, formatPercent } from "../utils/format";

import RangeBucketBar from "../components/analytics/RangeBucketBar";
import KpiCard from "../components/analytics/KpiCard";
import TrendsTable from "../components/analytics/TrendsTable";
import InsightBlock from "../components/analytics/InsightBlock";
import ErrorBanner from "../components/analytics/ErrorBanner";
import SignalsPanel from "../components/analytics/SignalsPanel";
import BreakdownPanel from "../components/analytics/BreakdownPanel";

const KPI_DEFS = [
  { key: "generated", label: "Generated", format: "number", deltaFormat: "number", pctKey: "generated_change_pct" },
  { key: "approved", label: "Approved", format: "number", deltaFormat: "number", pctKey: "approved_change_pct" },
  { key: "approval_rate_pct", label: "Approval rate", format: "percent", deltaFormat: "pct_points" },
  { key: "archived", label: "Archived", format: "number", deltaFormat: "number", pctKey: "archived_change_pct" },
  { key: "suggestions_generated", label: "Suggestions", format: "number", deltaFormat: "number" },
  {
    key: "generated_from_suggestion",
    label: "From suggestions",
    format: "number",
    deltaFormat: "number",
    pctKey: "generated_from_suggestion_change_pct",
  },
];

function fmtValue(format, value) {
  if (format === "percent") return formatPercent(value);
  return formatNumber(value);
}

function computeDelta(deltaFormat, current, prev) {
  const c = Number(current);
  const p = Number(prev);
  if (Number.isNaN(c) || Number.isNaN(p)) return null;

  if (deltaFormat === "pct_points") {
    const d = c - p;
    return Math.round(d * 10) / 10; // 1 decimala
  }
  return c - p;
}

function fmtSignedPct(value) {
  if (value === null || value === undefined) return null;
  const n = Number(value);
  if (Number.isNaN(n)) return null;
  const sign = n > 0 ? "+" : "";
  return `${sign}${n.toFixed(1)}%`;
}

export default function AnalyticsPage() {
  const [range, setRange] = useState("30d");
  const [bucket, setBucket] = useState("day");
  const [compare, setCompare] = useState(true);

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const [insightLoading, setInsightLoading] = useState(false);
  const [error, setError] = useState("");

  const abortRef = useRef(null);

  // Payload mapping
  const snapshotSummary = data?.snapshot?.summary || {};
  const snapshotDelta = snapshotSummary?.delta || {};
  const snapshotWindow = snapshotSummary?.window || {};
  const signals = data?.snapshot?.signals || [];
  const breakdown = snapshotSummary?.marketing?.breakdown || null;

  // KPI source
  const summaryMarketing = snapshotSummary?.marketing || {};

  // Trends source
  const points = data?.trends?.marketing?.points || [];
  const totalsPrev = data?.trends?.marketing?.totals_prev || null;

  // Signal -> KPI mapping (badge na karticama)
  const signalByKpi = useMemo(() => {
    const map = {};
    for (const s of signals || []) {
      const t = String(s?.type || "");
      if (t === "content_growth_spike") map.generated = s;
      if (t === "approval_bottleneck") {
        map.approval_rate_pct = s;
        map.approved = s;
      }
      if (t === "ai_suggestions_unused") {
        map.generated_from_suggestion = s;
        map.suggestions_generated = s;
      }
    }
    return map;
  }, [signals]);

  async function loadDashboard(nextRange = range, nextBucket = bucket) {
    setError("");

    if (abortRef.current) abortRef.current.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    try {
      const res = await getDashboard({
        range: nextRange,
        bucket: nextBucket,
        signal: controller.signal,
      });

      if (!res || !res.snapshot || !res.trends) {
        throw new Error("Dashboard payload is empty (check API URL/proxy).");
      }

      setData(res);
    } catch (e) {
      if (e?.name === "AbortError") return;
      setError(e?.message || "Failed to load analytics.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard(range, bucket);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [range, bucket]);

  async function handleRefreshInsight() {
    setError("");
    setInsightLoading(true);
    try {
      await generateInsight({ range });
      const latest = await getLatestInsight({ range });
      setData((prev) => (prev ? { ...prev, insight: latest } : prev));
    } catch (e) {
      setError(e?.message || "Failed to refresh insight.");
    } finally {
      setInsightLoading(false);
    }
  }

  const kpis = useMemo(() => {
    return KPI_DEFS.map((k) => {
      const cur = summaryMarketing?.[k.key];
      const prev = totalsPrev ? totalsPrev?.[k.key] : null;

      // Ako je compare OFF, ne prikazuj prev/delta/pct
      const allowCompare = Boolean(compare && totalsPrev);

      const deltaAbs = allowCompare ? computeDelta(k.deltaFormat, cur, prev) : null;

      const metaParts = [];
      if (allowCompare) metaParts.push(`Prev: ${fmtValue(k.format, prev)}`);

      if (allowCompare && k.pctKey) {
        const pct = fmtSignedPct(snapshotDelta?.[k.pctKey]);
        if (pct) metaParts.push(pct);
      }

      const meta = metaParts.length ? metaParts.join(" · ") : null;

      let deltaLabel = "vs prev";
      if (k.deltaFormat === "pct_points" && typeof deltaAbs === "number") deltaLabel = "pp vs prev";

      return {
        key: k.key,
        label: k.label,
        value: fmtValue(k.format, cur),
        meta,
        delta: typeof deltaAbs === "number" ? deltaAbs : null,
        deltaLabel,
      };
    });
  }, [summaryMarketing, totalsPrev, snapshotDelta, compare]);

  const insight = data?.insight || null;

  return (
    <div className="a-page">
      <RangeBucketBar
        range={range}
        bucket={bucket}
        compare={compare}
        onCompareChange={setCompare}
        onRangeChange={setRange}
        onBucketChange={setBucket}
        onRefreshInsight={handleRefreshInsight}
        insightLoading={insightLoading}
        pageLoading={loading}
        snapshotCreatedAt={data?.snapshot?.created_at}
        insightCreatedAt={data?.insight?.created_at}
      />

      <div className="a-container">
        <ErrorBanner message={error} onRetry={() => loadDashboard(range, bucket)} />

        {!loading && snapshotWindow?.current?.from ? (
          <div className="a-muted" style={{ marginTop: 6 }}>
            Window: {snapshotWindow.current.from} → {snapshotWindow.current.to}
          </div>
        ) : null}

        <div className="a-grid a-grid--kpi">
          {kpis.map((k) => (
            <KpiCard
              key={k.key}
              label={k.label}
              value={k.value}
              meta={k.meta}
              delta={compare ? (typeof k.delta === "number" ? k.delta : null) : null}
              deltaLabel={k.deltaLabel}
              loading={loading}
              compare={compare}
              signal={signalByKpi?.[k.key] || null}
            />
          ))}
        </div>

        <div className="a-grid a-grid--main">
          {/* Left: Trends */}
          <TrendsTable
            trends={points}
            bucket={bucket}
            loading={loading}
            compare={compare}
            totalsPrev={compare ? totalsPrev : null}
          />

          {/* Right: Signals + Breakdown + AI Insights */}
          <div className="a-rightCol">
            <div className="a-stack">
              <SignalsPanel signals={signals} loading={loading} />
              <BreakdownPanel breakdown={breakdown} loading={loading} />

              <div className="a-sectionTitle">AI Insights</div>

              <div className="a-grid a-grid--insights">
                <InsightBlock
                  title="Insights"
                  loading={loading || insightLoading}
                  items={insight?.content?.insights || []}
                />
                <InsightBlock
                  title="Recommendations"
                  loading={loading || insightLoading}
                  items={insight?.content?.recommendations || []}
                />
                <InsightBlock
                  title="Risks"
                  loading={loading || insightLoading}
                  items={insight?.content?.risks || []}
                />
              </div>
            </div>
          </div>
        </div>

        <div className="a-footer">
          <div className="a-muted">
            Data source: snapshot.summary (KPI/delta) · trends.marketing (points/totals_prev) · range {range} · bucket {bucket}
            {compare ? " · compare ON" : " · compare OFF"}
          </div>
        </div>
      </div>
    </div>
  );
}