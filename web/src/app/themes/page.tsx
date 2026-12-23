"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { ArrowUpRight, Info } from "lucide-react";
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
import { CHART_COLORS, JOURNEY_STAGE_LABELS, dashboardData } from "@/lib/data";

export default function ThemesPage() {
  const [denominatorMode, setDenominatorMode] = useState<"all" | "relevant">("all");
  const { theme_summary, records, totals } = dashboardData;

  const displayThemes = useMemo(() => {
    const filtered =
      denominatorMode === "relevant"
        ? theme_summary.filter((t) => t.is_settlement_theme)
        : theme_summary.filter((t) => t.key !== "other");
    const denom = denominatorMode === "relevant" ? totals.relevant : totals.total_records;
    return filtered
      .map((t) => {
        const count =
          denominatorMode === "relevant" ? t.relevant_subset_records : t.unique_records;
        return {
          ...t,
          displayCount: count,
          displayPct: denom ? Number(((count / denom) * 100).toFixed(1)) : 0,
        };
      })
      .sort((a, b) => b.displayCount - a.displayCount);
  }, [theme_summary, denominatorMode, totals]);

  const journeyChart = useMemo(() => {
    const counts: Record<string, number> = {};
    records.forEach((r) => {
      counts[r.journey_stage] = (counts[r.journey_stage] || 0) + 1;
    });
    return Object.entries(counts)
      .map(([stage, count]) => ({
        stage: JOURNEY_STAGE_LABELS[stage] || stage,
        count,
      }))
      .sort((a, b) => b.count - a.count);
  }, [records]);

  const sentimentByTheme = useMemo(() => {
    return theme_summary
      .filter((t) => t.key !== "other")
      .slice(0, 8)
      .map((t) => {
        const matching = records.filter((r) => r.themes.includes(t.key));
        return {
          name: t.label,
          key: t.key,
          positive: matching.filter((r) => r.sentiment === "positive").length,
          neutral: matching.filter((r) => r.sentiment === "neutral").length,
          negative: matching.filter((r) => r.sentiment === "negative").length,
          total: matching.length,
        };
      });
  }, [theme_summary, records]);

  return (
    <div className="space-y-6">
      {/* Honesty / Denominator note */}
      <div className="flex flex-col justify-between gap-4 rounded-xl border border-blue-200 bg-blue-50/70 p-4 sm:flex-row sm:items-center">
        <div className="flex items-start gap-2.5 text-xs leading-relaxed text-blue-950">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue-700" />
          <div>
            <strong>Unique-record counting rule:</strong> Frequency in public feedback ≠ prevalence among all
            Splitwise users. Primary themes below come from{" "}
            <strong>full-corpus Groq LLM extraction (954/954 analytical-ready records, Prompt v2.0)</strong>{" "}
            with exact model provenance stamped per row; 28 ultra-short reviews remain <code>low_info_rule_only</code>.
          </div>
        </div>
        <div className="inline-flex shrink-0 rounded-lg border border-blue-200 bg-white p-1 text-xs">
          <button
            onClick={() => setDenominatorMode("all")}
            className={`rounded-md px-3 py-1.5 font-medium transition ${
              denominatorMode === "all"
                ? "bg-brand-600 text-white"
                : "text-slate-600 hover:bg-slate-50"
            }`}
          >
            All Records (n={totals.total_records})
          </button>
          <button
            onClick={() => setDenominatorMode("relevant")}
            className={`rounded-md px-3 py-1.5 font-medium transition ${
              denominatorMode === "relevant"
                ? "bg-brand-600 text-white"
                : "text-slate-600 hover:bg-slate-50"
            }`}
          >
            Settlement Subset (n={totals.relevant})
          </button>
        </div>
      </div>

      {/* Main bar chart */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">
              Unique Feedback Records by Problem Theme
            </h2>
            <p className="text-xs text-slate-500">
              Teal bars = settlement-journey themes · Slate/Amber = paywall noise, UPI requests, or general UX
            </p>
          </div>
        </div>
        <div className="h-[360px]">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={displayThemes}
              layout="vertical"
              margin={{ top: 4, right: 32, left: 24, bottom: 4 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" horizontal={false} />
              <XAxis type="number" tick={{ fontSize: 11, fill: "#475569" }} />
              <YAxis
                type="category"
                dataKey="label"
                width={175}
                tick={{ fontSize: 12, fill: "#334155" }}
              />
              <Tooltip
                formatter={(value: number, _name, props) => [
                  `${value} unique records (${props.payload.displayPct}%)`,
                  "Count",
                ]}
                contentStyle={{ borderRadius: 10, border: "1px solid #E2E8F0", fontSize: 12 }}
              />
              <Bar dataKey="displayCount" radius={[0, 6, 6, 0]}>
                {displayThemes.map((entry) => (
                  <Cell
                    key={entry.key}
                    fill={
                      entry.is_settlement_theme
                        ? CHART_COLORS.teal
                        : entry.key === "paywall_limits"
                        ? CHART_COLORS.amber
                        : CHART_COLORS.slate
                    }
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      {/* Journey stage + Sentiment cross-tab */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-slate-900">
            Distribution by Settlement Journey Stage
          </h3>
          <p className="mb-4 text-xs text-slate-500">
            Primary stage assigned per unique record (n={totals.total_records})
          </p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={journeyChart}
                layout="vertical"
                margin={{ top: 4, right: 24, left: 10, bottom: 4 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" horizontal={false} />
                <XAxis type="number" tick={{ fontSize: 11, fill: "#475569" }} />
                <YAxis
                  type="category"
                  dataKey="stage"
                  width={175}
                  tick={{ fontSize: 11, fill: "#334155" }}
                />
                <Tooltip contentStyle={{ borderRadius: 10, border: "1px solid #E2E8F0", fontSize: 12 }} />
                <Bar dataKey="count" fill={CHART_COLORS.blue} radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-slate-900">
            Sentiment Breakdown & Drill-Down
          </h3>
          <p className="mb-4 text-xs text-slate-500">
            Click any theme row to inspect exact supporting verbatim quotes in Data Explorer
          </p>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 text-[11px] font-semibold uppercase text-slate-500">
                <tr>
                  <th className="py-2 pr-3">Theme</th>
                  <th className="px-2 py-2 text-right">Unique</th>
                  <th className="px-2 py-2 text-right text-orange-700">Neg</th>
                  <th className="px-2 py-2 text-right text-slate-500">Neu</th>
                  <th className="px-2 py-2 text-right text-teal-700">Pos</th>
                  <th className="py-2 pl-2 text-right">Inspect</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {sentimentByTheme.map((row) => (
                  <tr key={row.key} className="hover:bg-slate-50">
                    <td className="py-2.5 pr-3 font-medium text-slate-800">{row.name}</td>
                    <td className="px-2 py-2.5 text-right font-semibold text-slate-900">{row.total}</td>
                    <td className="px-2 py-2.5 text-right text-orange-700">{row.negative}</td>
                    <td className="px-2 py-2.5 text-right text-slate-500">{row.neutral}</td>
                    <td className="px-2 py-2.5 text-right text-teal-700">{row.positive}</td>
                    <td className="py-2.5 pl-2 text-right">
                      <Link
                        href={`/explorer?theme=${row.key}`}
                        className="inline-flex items-center gap-0.5 font-semibold text-brand-700 hover:underline"
                      >
                        View <ArrowUpRight className="h-3 w-3" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
}
