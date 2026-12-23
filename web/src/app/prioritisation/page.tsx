"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import {
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Download,
  Info,
  RotateCcw,
  ShieldAlert,
  SlidersHorizontal,
} from "lucide-react";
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
  const [expandedId, setExpandedId] = useState<string | null>("OPP1");
  const [showRubric, setShowRubric] = useState(false);
  const totalWeight = weights.F + weights.S + weights.M + weights.C + weights.E;
  const sensitivity = opportunityReport.sensitivity_analysis;
  const rubric = opportunityReport.scoring_rubric;
  const provenance = opportunityReport.scoring_provenance;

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
      "groq_v2_measured_precision",
      "groq_v2_adjusted_hits",
      "groq_v2_adjusted_pct",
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
      "F_basis",
      "SMCE_basis",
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
      {/* Interpretation guardrail & provenance */}
      <div className="space-y-2 rounded-xl border border-amber-200 bg-amber-50/70 p-4 text-xs leading-relaxed text-amber-950">
        <div className="flex items-start gap-2">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
          <div>
            <strong>Structured Prioritisation Judgement — Not a Measured Probability:</strong>{" "}
            {provenance.score_interpretation}
          </div>
        </div>
        <div className="grid grid-cols-1 gap-2 pt-1 text-[11px] sm:grid-cols-2">
          <div className="rounded-lg border border-teal-200 bg-white/80 px-3 py-2 text-slate-700">
            <strong className="text-teal-800">Programmatic (`F`):</strong> {provenance.frequency_F}
          </div>
          <div className="rounded-lg border border-amber-200 bg-white/80 px-3 py-2 text-slate-700">
            <strong className="text-amber-800">Who assigned `S/M/C/E`:</strong>{" "}
            {provenance.other_dimensions_SMCE}
          </div>
        </div>
        <p className="text-[11px] text-slate-700">
          <strong>Three evidence pools separated:</strong> Precision-Adjusted Full-Corpus Groq LLM (<code>n={opportunityReport.denominator_groq_v2}</code> analytical-ready; precision <code>P</code> measured on frozen <code>n=20</code> golden set) · Clean Keyword Baseline (<code>n={opportunityReport.denominator_corpus}</code>, paywall excluded from coordination) · Curated Full-Text (<code>n={opportunityReport.denominator_curated}</code>).
        </p>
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
              onClick={() => setShowRubric((s) => !s)}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              {showRubric ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
              {showRubric ? "Hide 1–5 Rubric" : "View 1–5 Rubric"}
            </button>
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

        {/* Preset Weight Scenarios */}
        <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
          <span className="text-[11px] font-semibold text-slate-500">Quick scenarios:</span>
          {sensitivity.scenarios.map((sc) => (
            <button
              key={sc.id}
              onClick={() =>
                setWeights({
                  F: Math.round(sc.weights.F * 100),
                  S: Math.round(sc.weights.S * 100),
                  M: Math.round(sc.weights.M * 100),
                  C: Math.round(sc.weights.C * 100),
                  E: Math.round(sc.weights.E * 100),
                })
              }
              className="rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:border-brand-400 hover:bg-brand-50 hover:text-brand-800"
            >
              {sc.label}
            </button>
          ))}
        </div>

        {/* Collapsible 1-5 Rubric Definition */}
        {showRubric && (
          <div className="mt-4 grid grid-cols-1 gap-3 border-t border-slate-200 pt-4 md:grid-cols-2 lg:grid-cols-3">
            {(["F", "S", "M", "C", "E"] as const).map((dim) => {
              const r = rubric[dim];
              return (
                <div key={dim} className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 text-[11px]">
                  <div className="mb-2 flex items-center justify-between gap-2">
                    <span className="font-semibold text-slate-900">
                      {dim} — {r.name.split(" (")[0]}
                    </span>
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                        r.method === "programmatic"
                          ? "bg-teal-100 text-teal-800"
                          : "bg-amber-100 text-amber-800"
                      }`}
                    >
                      {r.method === "programmatic" ? "Programmatic" : "PM Judgement"}
                    </span>
                  </div>
                  <ul className="space-y-1 text-slate-600">
                    {(["5", "4", "3", "2", "1"] as const).map((lvl) => (
                      <li key={lvl} className="flex gap-1.5">
                        <span className="font-mono font-bold text-slate-800">{lvl}:</span>
                        <span>{r.levels[lvl]}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              );
            })}
          </div>
        )}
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
                <th className="px-3 py-3 text-right">LLM Adj. (F basis)<br />(hits×P / n={opportunityReport.denominator_groq_v2})</th>
                <th className="px-3 py-3 text-right">Cleaned Keyword<br />(Unique / n={opportunityReport.denominator_corpus})</th>
                <th className="px-3 py-3 text-right">Curated Reads<br />(n={opportunityReport.denominator_curated})</th>
                <th className="px-3 py-3">Severity / Metric</th>
                <th className="px-2 py-3 text-center">F / S·M·C·E<br /><span className="text-[9px] font-normal normal-case text-amber-700">(Auto / Judgement)</span></th>
                <th className="px-3 py-3 text-right">Score</th>
                <th className="px-4 py-3">Constraint Fit</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {ranked.map((c, idx) => {
                const ids = c.supporting_ids
                  ? c.supporting_ids.split(",").map((s) => s.trim()).filter(Boolean)
                  : [];
                const isExpanded = expandedId === c.opportunity_id;
                const sj = (c as unknown as {
                  score_justifications?: Record<
                    "F" | "S" | "M" | "C" | "E",
                    { score: number; method: string; evidence_ids: string[]; reason: string }
                  >;
                }).score_justifications;
                return (
                  <React.Fragment key={c.opportunity_id}>
                    <tr className="align-top hover:bg-slate-50/70">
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
                        {sj && (
                          <button
                            onClick={() =>
                              setExpandedId(isExpanded ? null : c.opportunity_id)
                            }
                            className="ml-1 inline-flex items-center gap-0.5 rounded border border-slate-200 bg-white px-1.5 py-0.5 text-[10px] font-semibold text-slate-700 hover:bg-slate-100"
                          >
                            {isExpanded ? (
                              <>
                                Hide score evidence <ChevronUp className="h-3 w-3" />
                              </>
                            ) : (
                              <>
                                Score evidence <ChevronDown className="h-3 w-3" />
                              </>
                            )}
                          </button>
                        )}
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3.5 text-right font-mono text-[11px]">
                      <div className="font-semibold text-blue-900">
                        {c.groq_v2_adjusted_hits.toFixed(2)}/{c.groq_v2_denominator} ({c.groq_v2_adjusted_pct}%)
                      </div>
                      <div className="text-slate-500">
                        {c.groq_v2_ai_hits} raw × {Math.round(c.groq_v2_measured_precision * 100)}% P
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3.5 text-right font-mono text-[11px]">
                      <div className="font-semibold text-slate-900">
                        {c.keyword_clean_unique_ids}/{c.keyword_denominator}
                      </div>
                      <div className="text-slate-500">({c.keyword_pct}%)</div>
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
                  {isExpanded && sj && (
                    <tr className="bg-slate-50/90">
                      <td colSpan={8} className="px-4 py-3">
                        <div className="grid grid-cols-1 gap-2.5 md:grid-cols-5">
                          {(["F", "S", "M", "C", "E"] as const).map((dim) => {
                            const item = sj[dim];
                            return (
                              <div
                                key={dim}
                                className="rounded-lg border border-slate-200 bg-white p-2.5 text-[11px]"
                              >
                                <div className="mb-1 flex items-center justify-between">
                                  <span className="font-bold text-slate-900">
                                    {dim}: {item.score}/5
                                  </span>
                                  <span
                                    className={`rounded px-1.5 py-0.5 text-[9px] font-semibold ${
                                      item.method === "programmatic"
                                        ? "bg-teal-100 text-teal-800"
                                        : "bg-amber-100 text-amber-800"
                                    }`}
                                  >
                                    {item.method === "programmatic" ? "Auto" : "JUDGEMENT"}
                                  </span>
                                </div>
                                <p className="leading-snug text-slate-600">{item.reason}</p>
                                {item.evidence_ids.length > 0 && (
                                  <div className="mt-1.5 flex flex-wrap gap-1">
                                    {item.evidence_ids.slice(0, 6).map((eid) => (
                                      <Link
                                        key={eid}
                                        href={`/explorer?id=${eid}`}
                                        className="rounded bg-slate-100 px-1 py-0.5 font-mono text-[9px] font-semibold text-brand-700 hover:bg-brand-50"
                                      >
                                        {eid}
                                      </Link>
                                    ))}
                                  </div>
                                )}
                              </div>
                            );
                          })}
                        </div>
                      </td>
                    </tr>
                  )}
                  </React.Fragment>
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

      {/* Weight + ±1 Score Perturbation Sensitivity Analysis */}
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="space-y-2 border-b border-slate-200 px-5 py-4">
          <h3 className="text-sm font-semibold text-slate-900">
            Sensitivity Check: Weights &amp; ±1 Score Perturbations
          </h3>
          <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs leading-relaxed text-amber-950">
            <strong>Plain Verdict:</strong> {sensitivity.plain_verdict}
          </div>
          <p className="text-xs text-slate-500">
            At full <code>n={opportunityReport.denominator_groq_v2}</code> LLM scale,{" "}
            <strong>{sensitivity.stability[0]?.opportunity_id}</strong> leads Default weights, while
            weight and <code>±1</code> perturbations reveal a close gap between{" "}
            <strong>Payment recording gaps (<code>OPP4</code>)</strong> and{" "}
            <strong>Trust in balance accuracy (<code>OPP1</code>)</strong> — confirming Part 3 India
            interviews must break the tie. <code>OPP7</code> (Out-of-Scope UPI) stays{" "}
            <strong>#7</strong> in every weight scenario.
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Opportunity</th>
                {sensitivity.scenarios.map((sc) => (
                  <th key={sc.id} className="px-3 py-2.5 text-center">
                    {sc.label}
                  </th>
                ))}
                <th className="px-3 py-2.5 text-center">Min–Max Rank</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {sensitivity.stability.map((st) => (
                <tr key={st.opportunity_id} className="hover:bg-slate-50">
                  <td className="px-4 py-2.5 font-medium text-slate-800">
                    <span className="mr-1.5 font-mono text-[10px] text-slate-500">
                      {st.opportunity_id}
                    </span>
                    {st.potential_opportunity}
                  </td>
                  {sensitivity.scenarios.map((sc) => {
                    const rk =
                      st.ranks_by_scenario[sc.id as keyof typeof st.ranks_by_scenario];
                    return (
                      <td
                        key={sc.id}
                        className={`px-3 py-2.5 text-center font-mono font-semibold ${
                          rk === 1
                            ? "bg-teal-50 text-teal-800"
                            : "text-slate-700"
                        }`}
                      >
                        #{rk}
                      </td>
                    );
                  })}
                  <td className="px-3 py-2.5 text-center font-mono text-slate-600">
                    #{st.min_rank}–#{st.max_rank}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* ±1 Score Perturbation Summary */}
        <div className="grid grid-cols-1 gap-4 border-t border-slate-200 bg-slate-50/70 p-4 md:grid-cols-2">
          <div className="rounded-lg border border-slate-200 bg-white p-3 text-xs">
            <div className="font-semibold text-slate-900">
              One-at-a-Time (OAT) ±1 Score Perturbation ({sensitivity.score_perturbation_oat.total_tests} tests)
            </div>
            <p className="mt-1 text-slate-600">
              #1 flips:{" "}
              <strong className={sensitivity.score_perturbation_oat.top_1_changes ? "text-orange-700" : "text-teal-700"}>
                {sensitivity.score_perturbation_oat.top_1_changes_count} ({sensitivity.score_perturbation_oat.top_1_changes ? "YES" : "NO"})
              </strong>
              {sensitivity.score_perturbation_oat.top_1_changes
                ? ` — modest single-dimension shifts (e.g., ${sensitivity.score_perturbation_oat.flips[0]?.change}) flip #1 to ${sensitivity.score_perturbation_oat.flips[0]?.new_top_1_id}.`
                : " — no single ±1 change alone knocks #1 out."}
            </p>
          </div>
          <div className="rounded-lg border border-orange-200 bg-white p-3 text-xs">
            <div className="font-semibold text-slate-900">
              Pairwise ±1 Shift: #1 (−1) AND Runner-Up (+1) ({sensitivity.score_perturbation_pairwise.total_tests} tests)
            </div>
            <p className="mt-1 text-slate-600">
              #1 flips:{" "}
              <strong className="text-orange-700">
                {sensitivity.score_perturbation_pairwise.top_1_changes_count} (YES)
              </strong>
              . Sample flips:
            </p>
            <ul className="mt-1.5 space-y-0.5 font-mono text-[10px] text-slate-700">
              {sensitivity.score_perturbation_pairwise.flips.slice(0, 5).map((fl) => (
                <li key={fl.change}>
                  {fl.change} → <strong>{fl.new_top_1_id}</strong> ({fl.new_top_1_score.toFixed(2)} vs {fl.old_top_1_new_score.toFixed(2)})
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>
    </div>
  );
}
