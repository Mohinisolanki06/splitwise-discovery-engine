"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { CheckCircle2, Download, RotateCcw, ShieldAlert, SlidersHorizontal } from "lucide-react";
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
import { CHART_COLORS } from "@/lib/data";
import opportunityReport from "@/data/opportunity_report.json";

const DEFAULT_WEIGHTS = { F: 20, S: 20, M: 25, C: 20, E: 15 };

export default function PrioritisationPage() {
  const [weights, setWeights] = useState(DEFAULT_WEIGHTS);
  const totalWeight = weights.F + weights.S + weights.M + weights.C + weights.E;

  const ranked = useMemo(() => {
    const norm = totalWeight || 1;
    return opportunityReport.opportunities
      .map((c) => {
        const score =
          (weights.F * c.F +
            weights.S * c.S +
            weights.M * c.M +
            weights.C * c.C +
            weights.E * c.E) /
          norm;
        return { ...c, liveScore: Number(score.toFixed(2)) };
      })
      .sort((a, b) => b.liveScore - a.liveScore || b.human_verified_hits - a.human_verified_hits);
  }, [weights, totalWeight]);

  const exportCsv = () => {
    const headers = [
      "opportunity_id",
      "potential_opportunity",
      "keyword_clean_unique_ids",
      "keyword_denominator",
      "keyword_pct",
      "groq_v2_ai_hits",
      "groq_v2_denominator",
      "groq_v2_pct",
      "human_verified_hits",
      "human_verified_denominator",
      "human_verified_pct",
      "severity_high",
      "metric_relevance",
      "controllability",
      "F",
      "S",
      "M",
      "C",
      "E",
      "live_weighted_score",
      "constraint_status",
      "supporting_ids",
    ];
    const esc = (v: unknown) => `"${String(v ?? "").replaceAll('"', '""')}"`;
    const rows = [
      headers.join(","),
      ...ranked.map((r) =>
        headers.map((h) => esc((r as unknown as Record<string, unknown>)[h])).join(",")
      ),
    ];
    const blob = new Blob([rows.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "splitwise_opportunity_comparison_cleaned.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* Cleaning verification notice */}
      <div className="rounded-xl border border-brand-200 bg-brand-50/60 p-4 text-xs leading-relaxed text-slate-800">
        <strong>Paywall Noise Removed &amp; Three Evidence Pools Separated:</strong>{" "}
        {opportunityReport.cleaning_note} All percentages display their exact denominator:
        <strong> Keyword Cleaned (<code>n={opportunityReport.denominator_corpus}</code>)</strong>,{" "}
        <strong>Groq v2.0 AI-Classified (<code>n={opportunityReport.denominator_groq_v2}</code>)</strong>, and{" "}
        <strong>Human-Verified Full-Text (<code>n={opportunityReport.denominator_curated}</code>)</strong>.{" "}
        Frequency score <code>F</code> is computed programmatically ({opportunityReport.frequency_scoring_rule}).
      </div>

      {/* Formula & sliders */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="h-4 w-4 text-brand-600" />
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                5-Dimension Opportunity Comparison Matrix (Cleaned)
              </h2>
              <p className="text-xs text-slate-500">
                Default formula: Score = 0.20F + 0.20S + 0.25M + 0.20C + 0.15E (out of 5.0). Adjust
                weights to stress-test sensitivity.
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => setWeights(DEFAULT_WEIGHTS)}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              <RotateCcw className="h-3.5 w-3.5" /> Reset Weights
            </button>
            <button
              onClick={exportCsv}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
            >
              <Download className="h-3.5 w-3.5" /> Export Report CSV
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {(
            [
              ["F", "Frequency (cleaned unique hits)"],
              ["S", "Severity"],
              ["M", "7-Day Metric Relevance"],
              ["C", "Controllability (Constraints)"],
              ["E", "Evidence Strength"],
            ] as const
          ).map(([key, label]) => (
            <div key={key} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <div className="mb-1.5 flex items-center justify-between text-xs">
                <span className="font-semibold text-slate-700">{key}</span>
                <span className="font-mono font-bold text-brand-700">
                  {totalWeight ? Math.round((weights[key] / totalWeight) * 100) : 0}%
                </span>
              </div>
              <input
                type="range"
                min={0}
                max={40}
                value={weights[key]}
                onChange={(e) =>
                  setWeights((prev) => ({ ...prev, [key]: Number(e.target.value) }))
                }
                className="w-full accent-teal-600"
              />
              <p className="mt-1 text-[11px] text-slate-500">{label}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Bar chart */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-4 text-sm font-semibold text-slate-900">
          Weighted Opportunity Score Comparison (Out of 5.0)
        </h3>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={ranked}
              layout="vertical"
              margin={{ top: 4, right: 28, left: 24, bottom: 4 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" horizontal={false} />
              <XAxis type="number" domain={[0, 5]} tick={{ fontSize: 11, fill: "#475569" }} />
              <YAxis
                type="category"
                dataKey="potential_opportunity"
                width={260}
                tick={{ fontSize: 11, fill: "#334155" }}
              />
              <Tooltip contentStyle={{ borderRadius: 10, border: "1px solid #E2E8F0", fontSize: 12 }} />
              <Bar dataKey="liveScore" name="Weighted Score / 5" radius={[0, 6, 6, 0]}>
                {ranked.map((r) => (
                  <Cell
                    key={r.opportunity_id}
                    fill={
                      r.constraint_status.startsWith("Compliant")
                        ? CHART_COLORS.teal
                        : CHART_COLORS.vermilion
                    }
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      {/* Full evidence-separated comparison table */}
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Rank / Potential Opportunity</th>
                <th className="px-3 py-3 text-right">Cleaned Keyword<br />(Unique / n=982)</th>
                <th className="px-3 py-3 text-right">Groq v2.0 AI<br />(n=20)</th>
                <th className="px-3 py-3 text-right">Human Verified<br />(n=30)</th>
                <th className="px-3 py-3">Severity / Metric</th>
                <th className="px-2 py-3 text-center">F/S/M/C/E</th>
                <th className="px-3 py-3 text-right">Score</th>
                <th className="px-4 py-3">Constraint Fit</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {ranked.map((c, idx) => {
                const ids = c.supporting_ids
                  ? c.supporting_ids.split(",").map((s) => s.trim()).filter(Boolean)
                  : [];
                return (
                  <tr key={c.opportunity_id} className="align-top hover:bg-slate-50/70">
                    <td className="max-w-xs px-4 py-3.5">
                      <div className="flex items-center gap-2">
                        <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-slate-100 text-[11px] font-bold text-slate-700">
                          {idx + 1}
                        </span>
                        <span className="font-semibold text-slate-900">
                          {c.potential_opportunity}
                        </span>
                      </div>
                      <p className="mt-1 pl-7 text-[11px] leading-relaxed text-slate-600">
                        {c.rationale}
                      </p>
                      <div className="mt-1.5 flex flex-wrap items-center gap-1 pl-7">
                        {ids.map((id) => (
                          <Link
                            key={id}
                            href={`/explorer?id=${id}`}
                            className="rounded bg-brand-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-brand-700 ring-1 ring-inset ring-brand-200 hover:bg-brand-100"
                          >
                            {id}
                          </Link>
                        ))}
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3.5 text-right font-mono text-[11px]">
                      <div className="font-semibold text-slate-900">
                        {c.keyword_clean_unique_ids}/{c.keyword_denominator}
                      </div>
                      <div className="text-slate-500">({c.keyword_pct}%)</div>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3.5 text-right font-mono text-[11px]">
                      <div className="font-semibold text-blue-800">
                        {c.groq_v2_ai_hits}/{c.groq_v2_denominator}
                      </div>
                      <div className="text-slate-500">({c.groq_v2_pct}%)</div>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3.5 text-right font-mono text-[11px]">
                      <div className="font-semibold text-teal-800">
                        {c.human_verified_hits}/{c.human_verified_denominator}
                      </div>
                      <div className="text-slate-500">
                        ({c.human_verified_pct}%) · {c.human_india_count} IN
                      </div>
                    </td>
                    <td className="px-3 py-3.5 text-[11px]">
                      <div className="font-medium text-slate-800">
                        H:{c.severity_high} M:{c.severity_medium} L:{c.severity_low}
                      </div>
                      <div className="mt-0.5 text-slate-500">{c.metric_relevance}</div>
                      <div className="mt-0.5 text-[10px] font-medium text-amber-800">
                        {c.validation_status}
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-2 py-3.5 text-center font-mono text-[11px] text-slate-700">
                      {c.F}/{c.S}/{c.M}/{c.C}/{c.E}
                    </td>
                    <td className="whitespace-nowrap px-3 py-3.5 text-right text-sm font-bold text-slate-900">
                      {c.liveScore.toFixed(2)}
                    </td>
                    <td className="px-4 py-3.5">
                      {c.constraint_status.startsWith("Compliant") ? (
                        <span className="inline-flex items-center gap-1 rounded-full border border-teal-200 bg-teal-50 px-2 py-0.5 text-[11px] font-medium text-teal-800">
                          <CheckCircle2 className="h-3 w-3" /> {c.constraint_status}
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-full border border-orange-200 bg-orange-50 px-2 py-0.5 text-[11px] font-medium text-orange-800">
                          <ShieldAlert className="h-3 w-3" /> Restricted
                        </span>
                      )}
                      <p className="mt-1 text-[11px] text-slate-500">{c.controllability}</p>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="border-t border-slate-200 bg-slate-50 px-4 py-2.5 text-[11px] text-slate-500">
          {opportunityReport.paywall_unique_ids_total}/{opportunityReport.denominator_corpus} (
          {((opportunityReport.paywall_unique_ids_total / opportunityReport.denominator_corpus) * 100).toFixed(1)}
          %) unique records match <code>paywall_limits</code> and are strictly excluded from{" "}
          <code>coordination</code> counts.
        </div>
      </section>
    </div>
  );
}
