"use client";

import React, { useMemo } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Database,
  Globe2,
  ShieldAlert,
  SmilePlus,
  Target,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CHART_COLORS, dashboardData } from "@/lib/data";
import { StatCard } from "@/components/StatCard";

export default function OverviewPage() {
  const { totals, records, sources_status } = dashboardData;

  const sourceChart = useMemo(() => {
    const map: Record<string, number> = {};
    records.forEach((r) => {
      map[r.source] = (map[r.source] || 0) + 1;
    });
    return Object.entries(map).map(([name, count]) => ({
      name: name.replace("Public Forum (Hacker News)", "Hacker News"),
      count,
    }));
  }, [records]);

  const ratingChart = useMemo(() => {
    const buckets: Record<number, { rating: string; count: number; color: string }> = {
      1: { rating: "1 ★", count: 0, color: CHART_COLORS.vermilion },
      2: { rating: "2 ★", count: 0, color: CHART_COLORS.amber },
      3: { rating: "3 ★", count: 0, color: CHART_COLORS.slate },
      4: { rating: "4 ★", count: 0, color: CHART_COLORS.sky },
      5: { rating: "5 ★", count: 0, color: CHART_COLORS.teal },
    };
    records.forEach((r) => {
      if (r.rating && buckets[r.rating]) buckets[r.rating].count += 1;
    });
    return Object.values(buckets);
  }, [records]);

  const geoChart = useMemo(
    () => [
      { label: "Unknown (no text signal)", count: totals.geo_unknown, color: CHART_COLORS.slate },
      { label: "Global / other (explicit)", count: totals.geo_global, color: CHART_COLORS.purple },
      { label: "India (explicit text signal)", count: totals.geo_india, color: CHART_COLORS.blue },
    ],
    [totals]
  );

  const yearChart = useMemo(() => {
    const map: Record<string, number> = {};
    records.forEach((r) => {
      const y = r.date && r.date.length >= 4 && r.date !== "unknown" ? r.date.slice(0, 4) : "Unknown";
      if (y === "Unknown" || Number(y) >= 2020) {
        map[y] = (map[y] || 0) + 1;
      } else {
        map["Pre-2020"] = (map["Pre-2020"] || 0) + 1;
      }
    });
    return Object.entries(map)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([year, count]) => ({ year, count }));
  }, [records]);

  const ratedCount = ratingChart.reduce((acc, item) => acc + item.count, 0);
  const oneStarPct = ratedCount ? ((ratingChart[0].count / ratedCount) * 100).toFixed(1) : "0";
  const fiveStarPct = ratedCount ? ((ratingChart[4].count / ratedCount) * 100).toFixed(1) : "0";

  const IN_SCOPE_SETTLEMENT = new Set([
    "payment_recording",
    "trust_accuracy",
    "settlement_responsibility",
    "balance_clarity",
    "coordination",
    "expense_splitting",
  ]);
  const llmRecords = records.filter((r) => r.classification_source === "groq_llm_v2_prompt");
  const llmCount = llmRecords.length || totals.total_records;
  const inScopeCount = llmRecords.filter((r) => IN_SCOPE_SETTLEMENT.has(r.primary_theme)).length;
  const noiseCount = llmRecords.filter(
    (r) => r.primary_theme === "paywall_limits" || r.primary_theme === "usability"
  ).length;
  const indiaInScopeCount = llmRecords.filter(
    (r) => r.country === "India" && IN_SCOPE_SETTLEMENT.has(r.primary_theme)
  ).length;

  return (
    <div className="space-y-6">
      {/* Objective banner */}
      <section className="rounded-2xl border border-brand-200 bg-gradient-to-r from-brand-50 via-white to-blue-50 p-5">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
          <div className="max-w-3xl">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-brand-700">
              Strategic Growth Objective
            </p>
            <h2 className="mt-1 text-lg font-bold text-slate-900">
              Increase the % of shared expenses fully settled within 7 days of being added
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-slate-600">
              This engine moves beyond sentiment summaries to quantify user problems, isolate
              paywall noise from settlement friction, document geography & complaint bias honestly,
              and compare constraint-compliant opportunities.
            </p>
          </div>
          <div className="flex shrink-0 flex-wrap gap-2">
            <Link
              href="/explorer"
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-brand-700"
            >
              Explore {totals.total_records} Records
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
            <Link
              href="/tester"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              Test Live Classifier
            </Link>
          </div>
        </div>
      </section>

      {/* KPI cards */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Unique Verbatim Records"
          value={totals.total_records.toLocaleString()}
          subtext={`Collected ${totals.date_min} to ${totals.date_max} · PII redacted`}
          icon={<Database className="h-4 w-4" />}
          accent="teal"
        />
        <StatCard
          label="In-Scope Settlement Issues"
          value={inScopeCount}
          subtext={`${((inScopeCount / llmCount) * 100).toFixed(1)}% of ${llmCount} LLM · ${totals.relevant} broad relevant · ${noiseCount} paywall/usability`}
          icon={<Target className="h-4 w-4" />}
          accent="blue"
        />
        <StatCard
          label="Explicit India Signals"
          value={totals.geo_india}
          subtext={`${indiaInScopeCount} in-scope settlement · ${totals.geo_unknown} unknown geo (strict v2.0)`}
          icon={<Globe2 className="h-4 w-4" />}
          accent="blue"
        />
        <StatCard
          label="Smooth / Fast-Settle Praise"
          value={totals.fast_or_smooth_mentions}
          subtext="Tracks silent-settlement counter-evidence vs complaints"
          icon={<SmilePlus className="h-4 w-4" />}
          accent="amber"
        />
      </section>

      {/* Charts row 1 */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Verbatim Feedback by Source</h3>
              <p className="text-xs text-slate-500">
                Denominator: {totals.total_records} unique verbatim records (Reddit notes excluded)
              </p>
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={sourceChart} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="name" tick={{ fontSize: 12, fill: "#475569" }} />
                <YAxis tick={{ fontSize: 12, fill: "#475569" }} />
                <Tooltip
                  contentStyle={{ borderRadius: 10, border: "1px solid #E2E8F0", fontSize: 12 }}
                />
                <Bar dataKey="count" name="Unique Records" radius={[6, 6, 0, 0]}>
                  {sourceChart.map((_, i) => (
                    <Cell
                      key={i}
                      fill={[CHART_COLORS.teal, CHART_COLORS.blue, CHART_COLORS.purple][i % 3]}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">
                App Store Rating Distribution (Complaint Bias Check)
              </h3>
              <p className="text-xs text-slate-500">
                Rated pool (n={ratedCount}): {oneStarPct}% are 1★ vs {fiveStarPct}% are 5★ — polarized
              </p>
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={ratingChart} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="rating" tick={{ fontSize: 12, fill: "#475569" }} />
                <YAxis tick={{ fontSize: 12, fill: "#475569" }} />
                <Tooltip
                  contentStyle={{ borderRadius: 10, border: "1px solid #E2E8F0", fontSize: 12 }}
                />
                <Bar dataKey="count" name="Reviews" radius={[6, 6, 0, 0]}>
                  {ratingChart.map((entry, idx) => (
                    <Cell key={idx} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      {/* Charts row 2 */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-slate-900">
            Publication Year Coverage
          </h3>
          <p className="mb-4 text-xs text-slate-500">
            Tracks recency so post-paywall (2023–2026) spikes are visible separately from older reviews
          </p>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={yearChart} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="year" tick={{ fontSize: 11, fill: "#475569" }} />
                <YAxis tick={{ fontSize: 11, fill: "#475569" }} />
                <Tooltip
                  contentStyle={{ borderRadius: 10, border: "1px solid #E2E8F0", fontSize: 12 }}
                />
                <Bar dataKey="count" name="Records" fill={CHART_COLORS.sky} radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-slate-900">
            Geography Verification Honesty
          </h3>
          <p className="mb-4 text-xs text-slate-500">
            Storefront=in is NOT treated as verified Indian residency — only explicit text signals count
          </p>
          <div className="space-y-4 pt-2">
            {geoChart.map((item) => {
              const pct = totals.total_records
                ? (item.count / totals.total_records) * 100
                : 0;
              return (
                <div key={item.label}>
                  <div className="mb-1 flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-700">{item.label}</span>
                    <span className="font-semibold text-slate-900">
                      {item.count} ({pct.toFixed(1)}%)
                    </span>
                  </div>
                  <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full transition-all"
                      style={{ width: `${Math.max(pct, 1.5)}%`, backgroundColor: item.color }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
          <div className="mt-5 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs leading-relaxed text-amber-900">
            <strong>Key catch:</strong> Google Play returned <strong>100/100 identical reviews</strong>{" "}
            for <code className="rounded bg-amber-100 px-1">country=us</code> and{" "}
            <code className="rounded bg-amber-100 px-1">country=in</code> (lang=en). Deduplicating on
            merge removed all 100 overlaps and preserved dataset integrity.
          </div>
        </div>
      </section>

      {/* Source pipeline status + reviewer walkthrough */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">Collection Pipeline Status</h3>
            <Link href="/insights" className="text-xs font-medium text-brand-700 hover:underline">
              View full log →
            </Link>
          </div>
          <div className="divide-y divide-slate-100">
            {sources_status.map((s) => (
              <div key={s.source} className="flex flex-col justify-between gap-2 py-2.5 sm:flex-row sm:items-center">
                <div className="min-w-0">
                  <p className="text-xs font-semibold text-slate-800">{s.source}</p>
                  <p className="text-[11px] text-slate-500">{s.note}</p>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <span className="text-xs font-semibold text-slate-700">
                    {s.count > 0 ? `${s.count} records` : "—"}
                  </span>
                  {s.status === "collected" ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2 py-0.5 text-[11px] font-medium text-teal-800 ring-1 ring-inset ring-teal-200">
                      <CheckCircle2 className="h-3 w-3" /> Collected
                    </span>
                  ) : s.status === "restricted" ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-orange-50 px-2 py-0.5 text-[11px] font-medium text-orange-800 ring-1 ring-inset ring-orange-200">
                      <ShieldAlert className="h-3 w-3" /> 403/429 Respected
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600 ring-1 ring-inset ring-slate-200">
                      <AlertTriangle className="h-3 w-3" /> {s.status === "pending_key" ? "Key Pending" : "Template Ready"}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-slate-900">Suggested Reviewer Walkthrough</h3>
          <p className="mt-1 text-xs text-slate-500">Follow the sidebar top to bottom:</p>
          <ol className="mt-4 space-y-2.5 text-xs text-slate-700">
            <li className="flex gap-2">
              <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-50 font-semibold text-brand-700">1</span>
              <span>Inspect raw sources & filter settlement quotes in <strong>Data Explorer</strong>.</span>
            </li>
            <li className="flex gap-2">
              <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-50 font-semibold text-brand-700">2</span>
              <span>Compare theme counts & paywall noise in <strong>Themes & Problems</strong>.</span>
            </li>
            <li className="flex gap-2">
              <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-50 font-semibold text-brand-700">3</span>
              <span>Check silent-settlement & complaint bias in <strong>Segments & Bias</strong>.</span>
            </li>
            <li className="flex gap-2">
              <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-50 font-semibold text-brand-700">4</span>
              <span>Adjust weights in <strong>Prioritisation</strong> under project constraints.</span>
            </li>
            <li className="flex gap-2">
              <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-50 font-semibold text-brand-700">5</span>
              <span>Label golden-set samples in <strong>AI Quality</strong> & run <strong>Live Tester</strong>.</span>
            </li>
          </ol>
          <div className="mt-4 hidden">
            <Legend />
          </div>
        </div>
      </section>
    </div>
  );
}
