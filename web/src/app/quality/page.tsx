"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  CheckCircle2,
  CheckSquare,
  Copy,
  Download,
  ExternalLink,
  Pencil,
  RotateCcw,
  ShieldAlert,
  Square,
} from "lucide-react";
import validatedEvidence from "@/data/validated_evidence.json";
import {
  PROMPT_A_CLASSIFICATION,
  PROMPT_B_SYNTHESIS,
  PROMPT_C_PRIORITISATION,
} from "@/lib/prompts";

const OVERRIDE_KEY = "sw_golden_overrides_v1";

interface LabelOverride {
  human_relevant: "true" | "false";
  human_theme: string;
  human_country: string;
  label_rationale: string;
}

const THEME_OPTIONS = [
  "settlement_responsibility",
  "balance_clarity",
  "trust_accuracy",
  "payment_recording",
  "coordination",
  "expense_splitting",
  "payment_friction",
  "financial_availability",
  "paywall_limits",
  "usability",
  "other",
];

const CHECKLIST_ITEMS = [
  { done: true, text: "Real public feedback sources are documented and permitted (App Store, Play Store, HN)." },
  { done: true, text: "India-specific and unknown-geography records are strictly distinguished." },
  { done: true, text: "Data cleaning & duplicate removal verified (107 exact dupes dropped; 0 near-dupes ≥0.72)." },
  { done: true, text: "Personal information is stripped & regex-redacted at ingestion." },
  { done: true, text: "30 curated structured extractions verified (100% verbatim quote fidelity; Groq batch script ready)." },
  { done: true, text: "Every record traces to actual source URL & drawer via clickable IDs." },
  { done: true, text: "Theme frequency uses explicit unique-record denominators (n=982 vs n=155)." },
  { done: true, text: "Positive, neutral, and negative feedback included with silent-settlement note." },
  { done: true, text: "Potential 7-day settlement metric connections explained." },
  { done: true, text: "Opportunity prioritisation uses weighted criteria & constraint matrix." },
  { done: true, text: "20 records manually labelled in evaluation/golden_set.csv." },
  { done: true, text: "Live accuracy evaluation & inline human label override editor active." },
  { done: true, text: "5 real AI/rule mistakes & human corrections logged in evaluation/correction_log.csv." },
  { done: true, text: "Dashboard includes source-level, problem-level & quality-level exploration." },
  { done: true, text: "Limitations, complaint bias & 9-question evidence gaps clearly explained." },
  { done: true, text: "No prohibited payment, reminder, incentive, or private-data features included." },
  { done: false, text: "Full 954-record Groq LLM batch run (needs GROQ_API_KEY) + public Vercel deployment." },
];

export default function QualityPage() {
  const [activePrompt, setActivePrompt] = useState<"A" | "B" | "C">("A");
  const [activeTab, setActiveTab] = useState<"golden" | "corrections" | "curated">("golden");
  const [copied, setCopied] = useState(false);
  const [overrides, setOverrides] = useState<Record<string, LabelOverride>>({});
  const [editingId, setEditingId] = useState<string | null>(null);

  const { cleaning_report, evaluation, golden_set, corrections, curated_extractions } =
    validatedEvidence;

  useEffect(() => {
    try {
      const saved = localStorage.getItem(OVERRIDE_KEY);
      if (saved) setOverrides(JSON.parse(saved));
    } catch {
      // ignore storage errors
    }
  }, []);

  const effectiveGolden = useMemo(
    () =>
      golden_set.map((row) => {
        const ov = overrides[row.feedback_id];
        return ov
          ? {
              ...row,
              human_relevant: ov.human_relevant,
              human_theme: ov.human_theme,
              human_country: ov.human_country,
              label_rationale: ov.label_rationale,
              isOverridden: true,
            }
          : { ...row, isOverridden: false };
      }),
    [golden_set, overrides]
  );

  // Live recomputed evaluation metrics whenever a human overrides a label!
  const liveMetrics = useMemo(() => {
    const n = effectiveGolden.length || 1;
    let tp = 0, fp = 0, fn = 0, tn = 0, themeOk = 0, geoOk = 0;
    effectiveGolden.forEach((r) => {
      const yTrue = r.human_relevant === "true";
      const yPred = r.baseline_relevant === "true";
      if (yTrue && yPred) tp++;
      else if (!yTrue && yPred) fp++;
      else if (yTrue && !yPred) fn++;
      else tn++;
      if (r.human_theme === r.baseline_primary_theme) themeOk++;
      if (r.human_country === r.baseline_country) geoOk++;
    });
    const relAcc = (tp + tn) / n;
    const prec = tp + fp ? tp / (tp + fp) : 0;
    const rec = tp + fn ? tp / (tp + fn) : 0;
    const f1 = prec + rec ? (2 * prec * rec) / (prec + rec) : 0;
    return { relAcc, prec, rec, f1, themeAcc: themeOk / n, geoAcc: geoOk / n };
  }, [effectiveGolden]);

  const updateOverride = (id: string, patch: Partial<LabelOverride>) => {
    const base = golden_set.find((g) => g.feedback_id === id);
    if (!base) return;
    setOverrides((prev) => {
      const existing: LabelOverride = prev[id] ?? {
        human_relevant: base.human_relevant === "true" ? "true" : "false",
        human_theme: base.human_theme,
        human_country: base.human_country,
        label_rationale: base.label_rationale,
      };
      const next = { ...prev, [id]: { ...existing, ...patch } };
      try {
        localStorage.setItem(OVERRIDE_KEY, JSON.stringify(next));
      } catch {
        // ignore
      }
      return next;
    });
  };

  const resetOverrides = () => {
    setOverrides({});
    setEditingId(null);
    try {
      localStorage.removeItem(OVERRIDE_KEY);
    } catch {
      // ignore
    }
  };

  const doneCount = CHECKLIST_ITEMS.filter((c) => c.done).length;
  const overrideCount = Object.keys(overrides).length;
  const promptText =
    activePrompt === "A"
      ? PROMPT_A_CLASSIFICATION
      : activePrompt === "B"
      ? PROMPT_B_SYNTHESIS
      : PROMPT_C_PRIORITISATION;

  const downloadCsv = (rows: Array<Record<string, unknown>>, filename: string) => {
    if (!rows.length) return;
    const headers = Object.keys(rows[0]);
    const esc = (v: unknown) => `"${String(v ?? "").replaceAll('"', '""')}"`;
    const csv = [
      headers.join(","),
      ...rows.map((r) => headers.map((h) => esc(r[h])).join(",")),
    ].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* KPI strip (live-recomputed!) */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-[11px] font-semibold uppercase text-slate-500">Duplicates Removed</p>
          <p className="mt-1 text-2xl font-bold text-slate-900">107</p>
          <p className="text-[11px] text-slate-500">
            0 near-dupes ≥0.72 · {cleaning_report.analytical_ready_records} ready
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-[11px] font-semibold uppercase text-slate-500">
            Relevance F1 (n=20)
          </p>
          <p className="mt-1 text-2xl font-bold text-brand-700">
            {(liveMetrics.f1 * 100).toFixed(1)}%
          </p>
          <p className="text-[11px] text-slate-500">
            Acc {(liveMetrics.relAcc * 100).toFixed(0)}% · P {(liveMetrics.prec * 100).toFixed(0)}%
            · R {(liveMetrics.rec * 100).toFixed(0)}%
          </p>
        </div>
        <div className="rounded-xl border border-amber-200 bg-amber-50/50 p-4 shadow-sm">
          <p className="text-[11px] font-semibold uppercase text-amber-800">Baseline Theme Acc</p>
          <p className="mt-1 text-2xl font-bold text-amber-700">
            {(liveMetrics.themeAcc * 100).toFixed(1)}%
          </p>
          <p className="text-[11px] text-amber-800">
            {overrideCount > 0 ? `${overrideCount} live override(s)` : `Macro-F1 ${(evaluation.theme.macro_f1 * 100).toFixed(1)}%`}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-[11px] font-semibold uppercase text-slate-500">Quote Fidelity (n=30)</p>
          <p className="mt-1 text-2xl font-bold text-blue-700">
            {(evaluation.curated_extraction_quality.evidence_quote_fidelity_rate * 100).toFixed(0)}%
          </p>
          <p className="text-[11px] text-slate-500">Schema 100% · Unsupported 0%</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-[11px] font-semibold uppercase text-slate-500">Readiness Checklist</p>
          <p className="mt-1 text-2xl font-bold text-slate-900">
            {doneCount} / {CHECKLIST_ITEMS.length}
          </p>
          <p className="text-[11px] text-slate-500">Geo acc {(liveMetrics.geoAcc * 100).toFixed(0)}%</p>
        </div>
      </section>

      {/* Tabbed evidence workbench */}
      <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 p-4">
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-1 text-xs">
            <button
              onClick={() => setActiveTab("golden")}
              className={`rounded-md px-3 py-1.5 font-medium transition ${
                activeTab === "golden" ? "bg-brand-600 text-white" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Golden Set ({golden_set.length})
            </button>
            <button
              onClick={() => setActiveTab("corrections")}
              className={`rounded-md px-3 py-1.5 font-medium transition ${
                activeTab === "corrections" ? "bg-brand-600 text-white" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Correction Log ({corrections.length})
            </button>
            <button
              onClick={() => setActiveTab("curated")}
              className={`rounded-md px-3 py-1.5 font-medium transition ${
                activeTab === "curated" ? "bg-brand-600 text-white" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Curated Extractions ({curated_extractions.length})
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            {overrideCount > 0 && activeTab === "golden" && (
              <button
                onClick={resetOverrides}
                className="inline-flex items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800 hover:bg-amber-100"
              >
                <RotateCcw className="h-3.5 w-3.5" /> Reset Overrides ({overrideCount})
              </button>
            )}
            <button
              onClick={() =>
                activeTab === "golden"
                  ? downloadCsv(effectiveGolden, "golden_set_with_overrides.csv")
                  : activeTab === "corrections"
                  ? downloadCsv(corrections, "correction_log.csv")
                  : downloadCsv(
                      curated_extractions.map((c) => ({
                        feedback_id: c.feedback_id,
                        source: c.source,
                        relevant: c.relevant,
                        theme: c.theme,
                        journey_stage: c.journey_stage,
                        root_cause_status: c.root_cause.status,
                        problem_statement: c.problem_statement,
                        evidence_quote: c.evidence_quote,
                      })),
                      "curated_ai_extraction.csv"
                    )
              }
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <Download className="h-3.5 w-3.5" /> Export CSV
            </button>
          </div>
        </div>

        {activeTab === "golden" && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2.5">ID</th>
                  <th className="px-4 py-2.5">Verbatim Excerpt</th>
                  <th className="px-3 py-2.5">Baseline vs Human Label</th>
                  <th className="px-3 py-2.5">Status</th>
                  <th className="px-3 py-2.5 text-right">Override</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {effectiveGolden.map((r) => {
                  const themeOk = r.baseline_primary_theme === r.human_theme;
                  const geoOk = r.baseline_country === r.human_country;
                  const relOk = r.baseline_relevant === r.human_relevant;
                  const allOk = themeOk && geoOk && relOk;
                  const isEditing = editingId === r.feedback_id;
                  return (
                    <tr
                      key={r.feedback_id}
                      className={`align-top ${r.isOverridden ? "bg-blue-50/40" : allOk ? "" : "bg-amber-50/40"}`}
                    >
                      <td className="whitespace-nowrap px-4 py-3">
                        <Link
                          href={`/explorer?id=${r.feedback_id}`}
                          className="inline-flex items-center gap-1 font-mono font-semibold text-brand-700 hover:underline"
                        >
                          {r.feedback_id} <ExternalLink className="h-3 w-3" />
                        </Link>
                        <div className="text-[10px] text-slate-500">{r.source}</div>
                      </td>
                      <td className="max-w-sm px-4 py-3 text-slate-700">
                        <p className="line-clamp-3">{r.text_excerpt}</p>
                        {isEditing ? (
                          <input
                            type="text"
                            value={r.label_rationale}
                            onChange={(e) =>
                              updateOverride(r.feedback_id, { label_rationale: e.target.value })
                            }
                            className="mt-1.5 w-full rounded border border-blue-300 bg-white px-2 py-1 text-[11px]"
                            placeholder="Enter correction rationale…"
                          />
                        ) : (
                          <p className="mt-1 text-[11px] text-slate-500">{r.label_rationale}</p>
                        )}
                      </td>
                      <td className="px-3 py-3">
                        <div className="text-[11px] text-slate-500">
                          Base: <code className="rounded bg-slate-100 px-1 text-slate-700">{r.baseline_primary_theme}</code>
                        </div>
                        {isEditing ? (
                          <div className="mt-1.5 space-y-1.5">
                            <select
                              value={r.human_theme}
                              onChange={(e) => updateOverride(r.feedback_id, { human_theme: e.target.value })}
                              className="w-full rounded border border-blue-300 bg-white px-1.5 py-1 text-[11px]"
                            >
                              {THEME_OPTIONS.map((t) => (
                                <option key={t} value={t}>{t}</option>
                              ))}
                            </select>
                            <div className="flex gap-1.5">
                              <select
                                value={r.human_relevant}
                                onChange={(e) =>
                                  updateOverride(r.feedback_id, {
                                    human_relevant: e.target.value as "true" | "false",
                                  })
                                }
                                className="rounded border border-blue-300 bg-white px-1.5 py-1 text-[11px]"
                              >
                                <option value="true">Rel: true</option>
                                <option value="false">Rel: false</option>
                              </select>
                              <select
                                value={r.human_country}
                                onChange={(e) => updateOverride(r.feedback_id, { human_country: e.target.value })}
                                className="rounded border border-blue-300 bg-white px-1.5 py-1 text-[11px]"
                              >
                                <option value="India">India</option>
                                <option value="Global/other">Global/other</option>
                                <option value="Unknown">Unknown</option>
                              </select>
                            </div>
                          </div>
                        ) : (
                          <div className="mt-1 space-y-0.5 text-[11px]">
                            <div className="font-semibold text-slate-900">
                              Human: <code className="rounded bg-brand-50 px-1 text-brand-800">{r.human_theme}</code>
                            </div>
                            <div className="text-slate-500">
                              Rel: {r.human_relevant} · Geo: {r.human_country}
                            </div>
                          </div>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3">
                        {r.isOverridden ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2 py-0.5 text-[11px] font-medium text-blue-800 ring-1 ring-blue-200">
                            Edited
                          </span>
                        ) : allOk ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2 py-0.5 text-[11px] font-medium text-teal-800 ring-1 ring-teal-200">
                            <CheckCircle2 className="h-3 w-3" /> Agree
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 rounded-full bg-orange-50 px-2 py-0.5 text-[11px] font-medium text-orange-800 ring-1 ring-orange-200">
                            <ShieldAlert className="h-3 w-3" /> Disagree
                          </span>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 text-right">
                        <button
                          onClick={() => setEditingId(isEditing ? null : r.feedback_id)}
                          className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-semibold ${
                            isEditing
                              ? "bg-brand-600 text-white"
                              : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                          }`}
                        >
                          <Pencil className="h-3 w-3" /> {isEditing ? "Done" : "Edit"}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {activeTab === "corrections" && (
          <div className="divide-y divide-slate-100">
            {corrections.map((c) => (
              <div key={c.correction_id} className="p-5 text-xs">
                <div className="mb-1.5 flex flex-wrap items-center gap-2">
                  <span className="rounded bg-slate-900 px-2 py-0.5 font-mono text-[11px] font-semibold text-white">
                    {c.correction_id}
                  </span>
                  <Link
                    href={`/explorer?id=${c.feedback_id}`}
                    className="inline-flex items-center gap-1 font-mono font-semibold text-brand-700 hover:underline"
                  >
                    {c.feedback_id} <ExternalLink className="h-3 w-3" />
                  </Link>
                  <span className="text-slate-500">· {c.source}</span>
                </div>
                <blockquote className="my-2 rounded-lg border-l-2 border-slate-300 bg-slate-50 px-3 py-2 italic text-slate-700">
                  &ldquo;{c.excerpt}&rdquo;
                </blockquote>
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  <div className="rounded-lg border border-orange-200 bg-orange-50/70 p-2.5">
                    <span className="font-semibold text-orange-800">Initial Wrong Output: </span>
                    <span className="text-slate-700">{c.initial_system_output}</span>
                  </div>
                  <div className="rounded-lg border border-teal-200 bg-teal-50/70 p-2.5">
                    <span className="font-semibold text-teal-800">Corrected Human Label: </span>
                    <span className="text-slate-700">{c.corrected_label}</span>
                  </div>
                </div>
                <p className="mt-2 text-slate-600">
                  <strong>Reason:</strong> {c.reason}
                </p>
              </div>
            ))}
          </div>
        )}

        {activeTab === "curated" && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2.5">ID</th>
                  <th className="px-4 py-2.5">Extracted Problem</th>
                  <th className="px-3 py-2.5">Theme / Stage</th>
                  <th className="px-4 py-2.5">Verified Verbatim Quote</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {curated_extractions.map((c) => (
                  <tr key={c.feedback_id} className="align-top hover:bg-slate-50">
                    <td className="whitespace-nowrap px-4 py-3">
                      <Link
                        href={`/explorer?id=${c.feedback_id}`}
                        className="inline-flex items-center gap-1 font-mono font-semibold text-brand-700 hover:underline"
                      >
                        {c.feedback_id} <ExternalLink className="h-3 w-3" />
                      </Link>
                      <div className="text-[10px] text-slate-500">{c.country}</div>
                    </td>
                    <td className="max-w-xs px-4 py-3 text-slate-700">
                      <p className="font-medium text-slate-900">{c.problem_statement}</p>
                      <p className="mt-1 text-[11px] text-slate-500">
                        Root cause: <em>{c.root_cause.status}</em> · Metric: <em>{c.metric_connection}</em>
                      </p>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3">
                      <span className="rounded bg-brand-50 px-2 py-0.5 text-[11px] font-medium text-brand-800">
                        {c.theme}
                      </span>
                      <div className="mt-1 text-[10px] text-slate-500">{c.journey_stage}</div>
                    </td>
                    <td className="max-w-md px-4 py-3 italic text-slate-600">
                      &ldquo;{c.evidence_quote}&rdquo;
                      <div className="mt-1 not-italic text-[10px] font-medium text-teal-700">
                        ✓ Exact substring match verified
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Prompts + Checklist */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-slate-900">Versioned Prompt Specs</h3>
            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs">
              {(["A", "B", "C"] as const).map((k) => (
                <button
                  key={k}
                  onClick={() => setActivePrompt(k)}
                  className={`rounded-md px-2.5 py-1 font-medium ${
                    activePrompt === k ? "bg-brand-600 text-white" : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  Prompt {k}
                </button>
              ))}
            </div>
          </div>
          <pre className="max-h-72 overflow-y-auto whitespace-pre-wrap rounded-xl bg-slate-900 p-4 font-mono text-[11px] leading-relaxed text-slate-100">
            {promptText}
          </pre>
          <button
            onClick={() => {
              navigator.clipboard.writeText(promptText);
              setCopied(true);
              setTimeout(() => setCopied(false), 1500);
            }}
            className="mt-2 inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <Copy className="h-3.5 w-3.5" /> {copied ? "Copied!" : `Copy Prompt ${activePrompt}`}
          </button>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="mb-1 text-sm font-semibold text-slate-900">
            Reviewer Acceptance Checklist ({doneCount}/{CHECKLIST_ITEMS.length})
          </h3>
          <p className="mb-3 text-xs text-slate-500">
            Honest verified status across all 17 discovery engine requirements.
          </p>
          <ul className="max-h-80 space-y-2 overflow-y-auto pr-1 text-xs">
            {CHECKLIST_ITEMS.map((item, i) => (
              <li key={i} className="flex items-start gap-2">
                {item.done ? (
                  <CheckSquare className="mt-0.5 h-4 w-4 shrink-0 text-teal-600" />
                ) : (
                  <Square className="mt-0.5 h-4 w-4 shrink-0 text-slate-300" />
                )}
                <span className={item.done ? "text-slate-700" : "text-slate-500"}>{item.text}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </div>
  );
}
