"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { AlertCircle, ArrowUpRight, Download, EyeOff, Globe2, MessageSquareQuote, Smile } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CHART_COLORS, dashboardData } from "@/lib/data";
import geoReport from "@/data/geography_stratified_report.json";

type GeoCohortKey = "All" | "India" | "Global/other" | "Unknown";

export default function SegmentsPage() {
  const { records, reddit_context_notes, totals } = dashboardData;
  const [geoFilter, setGeoFilter] = useState<GeoCohortKey>("All");

  const cohortRecords = useMemo(
    () => (geoFilter === "All" ? records : records.filter((r) => r.country === geoFilter)),
    [records, geoFilter]
  );

  const segmentCounts = useMemo(() => {
    const map: Record<string, number> = {};
    cohortRecords.forEach((r) => {
      r.segments.forEach((s) => {
        map[s] = (map[s] || 0) + 1;
      });
    });
    const denom = cohortRecords.length || 1;
    return Object.entries(map)
      .map(([segment, count]) => ({
        segment,
        count,
        pct: Number(((count / denom) * 100).toFixed(1)),
      }))
      .sort((a, b) => b.count - a.count);
  }, [cohortRecords]);

  const smoothQuotes = useMemo(
    () => cohortRecords.filter((r) => r.mentions_fast_or_smooth).slice(0, 6),
    [cohortRecords]
  );

  const negSettlementQuotes = useMemo(
    () =>
      cohortRecords
        .filter((r) => r.relevance === "relevant" && r.sentiment === "negative")
        .slice(0, 4),
    [cohortRecords]
  );

  const cohorts = geoReport.cohorts as Record<
    "India" | "Global/other" | "Unknown",
    {
      count: number;
      share_of_corpus_pct: number;
      relevant_settlement_count: number;
      relevant_settlement_pct: number;
      avg_rating: number | null;
      rated_count: number;
      one_star_pct: number | null;
      sources: Record<string, number>;
      top_themes: Array<{ theme_key: string; label: string; unique_ids: number; denominator: number; pct: number }>;
      sample_ids: string[];
    }
  >;

  const comparisonThemes = useMemo(() => {
    const keys = cohorts.India.top_themes.map((t) => ({ key: t.theme_key, label: t.label }));
    const inMap = Object.fromEntries(cohorts.India.top_themes.map((t) => [t.theme_key, t]));
    const glMap = Object.fromEntries(cohorts["Global/other"].top_themes.map((t) => [t.theme_key, t]));
    const unMap = Object.fromEntries(cohorts.Unknown.top_themes.map((t) => [t.theme_key, t]));
    return keys
      .filter((k) => k.key !== "other")
      .map((k) => ({
        key: k.key,
        label: k.label,
        india: inMap[k.key],
        global: glMap[k.key],
        unknown: unMap[k.key],
      }));
  }, [cohorts]);

  const exportGeoCsv = () => {
    const headers = ["theme", "india_count", "india_denom", "india_pct", "global_count", "global_denom", "global_pct", "unknown_count", "unknown_denom", "unknown_pct"];
    const rows = [
      headers.join(","),
      ...comparisonThemes.map((t) =>
        [
          `"${t.label}"`,
          t.india.unique_ids, t.india.denominator, t.india.pct,
          t.global.unique_ids, t.global.denominator, t.global.pct,
          t.unknown.unique_ids, t.unknown.denominator, t.unknown.pct,
        ].join(",")
      ),
    ];
    const blob = new Blob([rows.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "geography_stratified_report.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* 3-Cohort Geography Separation Banner */}
      <section className="rounded-xl border border-blue-200 bg-blue-50/70 p-4">
        <div className="flex flex-col justify-between gap-3 md:flex-row md:items-center">
          <div className="flex items-start gap-2.5 text-xs leading-relaxed text-blue-950">
            <Globe2 className="mt-0.5 h-4 w-4 shrink-0 text-blue-700" />
            <div>
              <strong>Strict 3-Cohort Geography Separation (<code>v2.0-strict</code>):</strong>{" "}
              {geoReport.caution} Zero records discarded (
              <code>{cohorts.India.count} + {cohorts["Global/other"].count} + {cohorts.Unknown.count} = {geoReport.total_records}</code>
              ; {geoReport.reclassified_from_v1_ingestion_count} reclassified from v1 ingestion).
            </div>
          </div>
          <button
            onClick={exportGeoCsv}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-800"
          >
            <Download className="h-3.5 w-3.5" /> Export 3-Cohort CSV
          </button>
        </div>

        {/* Cohort cards */}
        <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-3">
          {(["India", "Global/other", "Unknown"] as const).map((g) => {
            const c = cohorts[g];
            const styles =
              g === "India"
                ? "border-blue-300 bg-white"
                : g === "Global/other"
                ? "border-purple-200 bg-white"
                : "border-slate-200 bg-white";
            const badge =
              g === "India"
                ? "bg-blue-100 text-blue-900"
                : g === "Global/other"
                ? "bg-purple-100 text-purple-900"
                : "bg-slate-100 text-slate-700";
            return (
              <div key={g} className={`rounded-xl border p-4 shadow-sm ${styles}`}>
                <div className="flex items-center justify-between">
                  <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${badge}`}>
                    {g === "India" ? "India-confirmed" : g}
                  </span>
                  <span className="font-mono text-xs text-slate-500">
                    {c.share_of_corpus_pct}% of {geoReport.total_records}
                  </span>
                </div>
                <p className="mt-2 text-2xl font-bold text-slate-900">
                  {c.count} <span className="text-xs font-medium text-slate-500">records</span>
                </p>
                <p className="mt-1 text-[11px] text-slate-600">
                  Settlement-relevant: <strong>{c.relevant_settlement_count}/{c.count} ({c.relevant_settlement_pct}%)</strong>
                </p>
                <p className="text-[11px] text-slate-500">
                  Avg rating: {c.avg_rating ?? "n/a"} ★ · 1★ share: {c.one_star_pct !== null ? `${c.one_star_pct}%` : "n/a"} (n={c.rated_count} rated)
                </p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Side-by-side 3-cohort theme comparison table */}
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 px-5 py-3.5">
          <h2 className="text-sm font-semibold text-slate-900">
            Theme Comparison by Verified Geography Cohort
          </h2>
          <p className="text-xs text-slate-500">
            Never extrapolate Global/other or Unknown rows as Indian user behavior. Every percentage shows its exact cohort denominator.
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-5 py-2.5">Theme</th>
                <th className="px-4 py-2.5 text-right text-blue-800">
                  India-confirmed (n={cohorts.India.count})
                </th>
                <th className="px-4 py-2.5 text-right text-purple-800">
                  Global/other (n={cohorts["Global/other"].count})
                </th>
                <th className="px-4 py-2.5 text-right text-slate-700">
                  Unknown (n={cohorts.Unknown.count})
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {comparisonThemes.map((t) => (
                <tr key={t.key} className="hover:bg-slate-50">
                  <td className="px-5 py-2.5 font-medium text-slate-800">{t.label}</td>
                  <td className="px-4 py-2.5 text-right font-mono text-blue-900">
                    {t.india.unique_ids}/{t.india.denominator} ({t.india.pct}%)
                  </td>
                  <td className="px-4 py-2.5 text-right font-mono text-purple-900">
                    {t.global.unique_ids}/{t.global.denominator} ({t.global.pct}%)
                  </td>
                  <td className="px-4 py-2.5 text-right font-mono text-slate-600">
                    {t.unknown.unique_ids}/{t.unknown.denominator} ({t.unknown.pct}%)
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Cohort filter switcher for segments & quotes below */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-xs font-medium text-slate-600">
          Filter group segments &amp; quotes below by geography cohort:
        </p>
        <div className="inline-flex rounded-lg border border-slate-200 bg-white p-1 text-xs shadow-sm">
          {(["All", "India", "Global/other", "Unknown"] as const).map((g) => {
            const count = g === "All" ? records.length : cohorts[g].count;
            return (
              <button
                key={g}
                onClick={() => setGeoFilter(g)}
                className={`rounded-md px-3 py-1.5 font-medium transition ${
                  geoFilter === g
                    ? "bg-brand-600 text-white"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {g} ({count})
              </button>
            );
          })}
        </div>
      </div>

      {/* Segment breakdown */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900">
            Group Segment Mentions ({geoFilter}, n={cohortRecords.length})
          </h2>
          <p className="mb-4 text-xs text-slate-500">
            Segments are NEVER guessed — most app-store reviews omit group context and remain Unknown.
          </p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={segmentCounts}
                layout="vertical"
                margin={{ top: 4, right: 24, left: 16, bottom: 4 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" horizontal={false} />
                <XAxis type="number" tick={{ fontSize: 11, fill: "#475569" }} />
                <YAxis
                  type="category"
                  dataKey="segment"
                  width={150}
                  tick={{ fontSize: 11, fill: "#334155" }}
                />
                <Tooltip
                  formatter={(v: number, _n, props) => [
                    `${v}/${cohortRecords.length} (${props.payload.pct}%)`,
                    "Mentions",
                  ]}
                  contentStyle={{ borderRadius: 10, border: "1px solid #E2E8F0", fontSize: 12 }}
                />
                <Bar dataKey="count" radius={[0, 6, 6, 0]}>
                  {segmentCounts.map((s) => (
                    <Cell
                      key={s.segment}
                      fill={s.segment === "Unknown" ? CHART_COLORS.slateLight : CHART_COLORS.teal}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            {segmentCounts
              .filter((s) => s.segment !== "Unknown")
              .map((s) => (
                <Link
                  key={s.segment}
                  href={`/explorer?segment=${encodeURIComponent(s.segment)}`}
                  className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:border-brand-400 hover:bg-brand-50 hover:text-brand-800"
                >
                  {s.segment} ({s.count}) <ArrowUpRight className="h-3 w-3" />
                </Link>
              ))}
          </div>
        </div>

        {/* Silent settlements & complaint bias */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center gap-2">
            <EyeOff className="h-4 w-4 text-amber-600" />
            <h2 className="text-sm font-semibold text-slate-900">
              Bias, Silent Settlements &amp; India Sample Limits
            </h2>
          </div>
          <div className="mt-4 space-y-3 text-xs leading-relaxed text-slate-700">
            <div className="rounded-lg border border-blue-200 bg-blue-50 p-3">
              <strong className="text-blue-900">1. Small India-Confirmed Subset ({cohorts.India.count}/{geoReport.total_records}):</strong>{" "}
              India-confirmed reviews are dominated by UPI/PhonePe/Paytm requests and subscription
              pricing anger — <strong>not</strong> enough alone to generalize all Indian Splitwise
              users. Validate with Indian primary interviews (Part 3).
            </div>
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
              <strong className="text-amber-900">2. Complaint / Negativity Bias:</strong> 44.3% of
              rated app-store reviews are 1★, heavily driven by free-tier expense caps &amp; annual
              pricing — isolated under <code className="rounded bg-amber-100 px-1">paywall_limits</code>{" "}
              (263/982, 26.8%) and excluded from <code className="rounded bg-amber-100 px-1">coordination</code>.
            </div>
            <div className="rounded-lg border border-teal-200 bg-teal-50 p-3">
              <strong className="text-teal-900">3. Counter-Evidence Tracking:</strong>{" "}
              {totals.fast_or_smooth_mentions}/{geoReport.total_records} records explicitly praise
              smooth/easy tracking or settling, contrasting silent fast settlements against complaints.
            </div>
          </div>
        </div>
      </section>

      {/* Quote contrast */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center gap-2">
            <Smile className="h-4 w-4 text-teal-600" />
            <h3 className="text-sm font-semibold text-slate-900">
              Smooth / Positive Signals ({geoFilter})
            </h3>
          </div>
          <div className="space-y-3">
            {smoothQuotes.length === 0 && (
              <p className="text-xs text-slate-500">No smooth/positive matches in this cohort.</p>
            )}
            {smoothQuotes.map((q) => (
              <Link
                key={q.id}
                href={`/explorer?id=${q.id}`}
                className="block rounded-lg border border-teal-100 bg-teal-50/50 p-3 text-xs hover:border-teal-300"
              >
                <div className="mb-1 flex items-center justify-between text-[11px] text-teal-800">
                  <span className="font-mono font-semibold">{q.id} · {q.country}</span>
                  <span>{q.rating ? `${q.rating} ★` : q.date}</span>
                </div>
                <p className="line-clamp-3 text-slate-700">{q.text}</p>
              </Link>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center gap-2">
            <AlertCircle className="h-4 w-4 text-orange-600" />
            <h3 className="text-sm font-semibold text-slate-900">
              Settlement-Relevant Negative Friction ({geoFilter})
            </h3>
          </div>
          <div className="space-y-3">
            {negSettlementQuotes.length === 0 && (
              <p className="text-xs text-slate-500">No negative settlement-relevant matches in this cohort.</p>
            )}
            {negSettlementQuotes.map((q) => (
              <Link
                key={q.id}
                href={`/explorer?id=${q.id}`}
                className="block rounded-lg border border-orange-100 bg-orange-50/50 p-3 text-xs hover:border-orange-300"
              >
                <div className="mb-1 flex items-center justify-between text-[11px] text-orange-800">
                  <span className="font-mono font-semibold">{q.id} · {q.country}</span>
                  <span>{dashboardData.theme_labels[q.primary_theme] || q.primary_theme}</span>
                </div>
                <p className="line-clamp-3 text-slate-700">{q.text}</p>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* Non-verbatim Reddit search index notes */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <MessageSquareQuote className="h-4 w-4 text-purple-600" />
            <div>
              <h3 className="text-sm font-semibold text-slate-900">
                Indexed Public Reddit Context Notes (Non-Verbatim — Excluded From Counts)
              </h3>
              <p className="text-xs text-slate-500">
                Direct Reddit JSON (403) / RSS (429) were respected without bypassing. Use solely as hypotheses for Part 3 Indian interviews.
              </p>
            </div>
          </div>
          <span className="rounded-full border border-purple-200 bg-purple-50 px-2.5 py-0.5 text-[11px] font-semibold text-purple-800">
            {reddit_context_notes.length} context notes
          </span>
        </div>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
          {reddit_context_notes.map((n) => (
            <div key={n.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs">
              <div className="mb-1 flex items-center justify-between text-[11px]">
                <span className="font-mono font-semibold text-purple-700">{n.id}</span>
                <span className="rounded bg-white px-1.5 py-0.5 text-slate-600 ring-1 ring-slate-200">
                  {n.country}
                </span>
              </div>
              <p className="mb-1.5 text-[11px] font-medium text-slate-500">{n.source_detail}</p>
              <p className="leading-relaxed text-slate-700">{n.text}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
