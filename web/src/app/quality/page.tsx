"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  CheckCircle2,
  Copy,
  Download,
  ExternalLink,
  FileText,
  Pencil,
  RotateCcw,
  ShieldAlert,
} from "lucide-react";
import validatedEvidence from "@/data/validated_evidence.json";
import qwenEval from "@/data/golden_benchmark_qwen_qwen3_8_27b.json";
import {
  PROMPT_A_CLASSIFICATION,
  PROMPT_B_SYNTHESIS,
  PROMPT_C_PRIORITISATION,
} from "@/lib/prompts";

const OVERRIDE_KEY = "sw_golden_overrides_v2";
const CLAIM_KEY = "sw_claim_verification_v2";

type SupportLabel =
  | ""
  | "supported"
  | "partially_supported"
  | "unsupported"
  | "unable_to_determine";

interface LabelOverride {
  human_relevant: "true" | "false";
  human_theme: string;
  human_country: string;
  label_rationale: string;
}

interface ClaimReviewState {
  support_label: SupportLabel;
  reviewer_note: string;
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
  "insufficient_evidence",
];

const pct = (v: number | null | undefined) =>
  v === null || v === undefined ? "Not evaluated" : `${(v * 100).toFixed(1)}%`;

export default function QualityPage() {
  const [activePrompt, setActivePrompt] = useState<"A" | "B" | "C">("A");
  const [activeTab, setActiveTab] = useState<
    "compare" | "claims" | "golden" | "corrections" | "log"
  >("compare");
  const [copied, setCopied] = useState(false);
  const [overrides, setOverrides] = useState<Record<string, LabelOverride>>({});
  const [claimReviews, setClaimReviews] = useState<Record<string, ClaimReviewState>>({});
  const [saveMsg, setSaveMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [savingClaims, setSavingClaims] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);

  const {
    evaluation,
    golden_set,
    groq_v2_extractions,
    corrections,
    ai_evidence_log_md,
  } = validatedEvidence;

  const baseEval = evaluation.baseline_evaluation;
  const v1Eval = evaluation.groq_v1_before;
  const v2Eval = evaluation.groq_v2_after;

  useEffect(() => {
    try {
      const ov = localStorage.getItem(OVERRIDE_KEY);
      if (ov) setOverrides(JSON.parse(ov));
      const cl = localStorage.getItem(CLAIM_KEY);
      const localClaims: Record<string, ClaimReviewState> = cl ? JSON.parse(cl) : {};
      if (Object.keys(localClaims).length > 0) {
        setClaimReviews(localClaims);
      }
      // Also hydrate from evaluation/claim_verification.csv on disk (never overwriting non-empty local edits)
      fetch("/api/claim-verification", { cache: "no-store" })
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => {
          if (!data?.rows) return;
          const merged: Record<string, ClaimReviewState> = { ...localClaims };
          for (const row of data.rows) {
            const fid = row.feedback_id;
            const diskLbl = (row.support_label || "") as SupportLabel;
            if (!fid) continue;
            if (!merged[fid]?.support_label && diskLbl) {
              merged[fid] = {
                support_label: diskLbl,
                reviewer_note: row.reviewer_note || "",
              };
            }
          }
          setClaimReviews(merged);
        })
        .catch(() => {});
    } catch {
      // ignore storage errors
    }
  }, []);

  const saveClaimsToDisk = async () => {
    setSavingClaims(true);
    setSaveMsg(null);
    try {
      const res = await fetch("/api/claim-verification", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reviews: claimReviews }),
      });
      const data = await res.json();
      if (!res.ok) {
        setSaveMsg({ ok: false, text: data.error || "Could not save to disk." });
      } else {
        setSaveMsg({
          ok: true,
          text: `Saved ${data.savedCount}/${data.totalRows} claim review(s) to ${data.path}. Run python src/evaluate.py to refresh JSON.`,
        });
      }
    } catch {
      setSaveMsg({ ok: false, text: "Network error while saving claim reviews." });
    } finally {
      setSavingClaims(false);
    }
  };

  // Genuine Unsupported Inference calculation — NEVER returns fake 0%!
  const liveClaimMetrics = useMemo(() => {
    const entries = Object.values(claimReviews).filter((c) => c.support_label !== "");
    const total = entries.length;
    if (total === 0) {
      return {
        status: "Not evaluated" as const,
        provenanceLabel: "Not evaluated",
        badgeLabel: "Pending",
        total: 0,
        awaiting: groq_v2_extractions.length,
        agentAssisted: 0,
        independentHuman: 0,
        supported: 0,
        partial: 0,
        unsupported: 0,
        unable: 0,
        unsupportedRate: null as number | null,
        partialRate: null as number | null,
      };
    }
    const agentAssisted = entries.filter((e) =>
      (e.reviewer_note || "").toLowerCase().includes("[agent-assisted")
    ).length;
    const independentHuman = total - agentAssisted;
    const provenanceLabel =
      agentAssisted === total
        ? "Agent-assisted review completed; independent human review pending"
        : agentAssisted > 0
        ? `Mixed review (${agentAssisted} agent-assisted, ${independentHuman} human); independent human review pending`
        : "Independent human review completed";
    const badgeLabel =
      agentAssisted === total
        ? "Agent-assisted"
        : agentAssisted > 0
        ? "Mixed · Human pending"
        : "Human-reviewed";
    const supported = entries.filter((e) => e.support_label === "supported").length;
    const partial = entries.filter((e) => e.support_label === "partially_supported").length;
    const unsupported = entries.filter((e) => e.support_label === "unsupported").length;
    const unable = entries.filter((e) => e.support_label === "unable_to_determine").length;
    return {
      status: "Evaluated" as const,
      provenanceLabel,
      badgeLabel,
      total,
      awaiting: Math.max(0, groq_v2_extractions.length - independentHuman),
      agentAssisted,
      independentHuman,
      supported,
      partial,
      unsupported,
      unable,
      unsupportedRate: unsupported / total,
      partialRate: partial / total,
    };
  }, [claimReviews, groq_v2_extractions.length]);

  const effectiveGolden = useMemo(
    () =>
      golden_set.map((row) => {
        const ov = overrides[row.feedback_id];
        return ov ? { ...row, ...ov, isOverridden: true } : { ...row, isOverridden: false };
      }),
    [golden_set, overrides]
  );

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
      } catch {}
      return next;
    });
  };

  const updateClaim = (id: string, patch: Partial<ClaimReviewState>) => {
    setClaimReviews((prev) => {
      const existing: ClaimReviewState = prev[id] ?? { support_label: "", reviewer_note: "" };
      const next = { ...prev, [id]: { ...existing, ...patch } };
      try {
        localStorage.setItem(CLAIM_KEY, JSON.stringify(next));
      } catch {}
      return next;
    });
  };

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

  const downloadMd = (text: string, filename: string) => {
    const blob = new Blob([text], { type: "text/markdown;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const geoLabels = ["India", "Global/other", "Unknown"] as const;
  const v2GeoCm = v2Eval?.geography_confusion_matrix as Record<string, Record<string, number>> | undefined;
  const promptText =
    activePrompt === "A"
      ? PROMPT_A_CLASSIFICATION
      : activePrompt === "B"
      ? PROMPT_B_SYNTHESIS
      : PROMPT_C_PRIORITISATION;

  return (
    <div className="space-y-6">
      {/* Version & Integrity Legend */}
      <section className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm lg:flex-row lg:items-center">
        <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-slate-600">
          <span><strong>Dataset:</strong> <code>{evaluation.dataset_version}</code></span>
          <span><strong>Golden Set:</strong> <code>{evaluation.golden_set_version}</code> ({evaluation.golden_set_size} frozen)</span>
          <span><strong>Models (n=954):</strong> <code>qwen/qwen3.8-27b</code> (590) · <code>openai/gpt-oss-120b</code> (360) · <code>openai/gpt-oss-20b</code> (4)</span>
          <span><strong>Prompt:</strong> <code>{evaluation.prompt_version}</code></span>
          <span><strong>Taxonomy:</strong> <code>v{evaluation.taxonomy_version}</code></span>
          <span><strong>Dates:</strong> {evaluation.evaluation_date} / 2026-12-24 (qwen)</span>
        </div>
        <div className="flex flex-wrap gap-1.5 text-[10px] font-semibold">
          <span className="rounded-full bg-teal-50 px-2 py-0.5 text-teal-800 ring-1 ring-teal-200">Measured</span>
          <span className="rounded-full bg-blue-50 px-2 py-0.5 text-blue-800 ring-1 ring-blue-200">Human-labelled</span>
          <span className="rounded-full bg-amber-50 px-2 py-0.5 text-amber-800 ring-1 ring-amber-200">Pending</span>
          <span className="rounded-full bg-purple-50 px-2 py-0.5 text-purple-800 ring-1 ring-purple-200">Model confidence</span>
        </div>
      </section>

      {/* Primary KPI Strip */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-6">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-[10px] font-semibold uppercase text-slate-500">
            <span>Golden Set</span>
            <span className="rounded bg-blue-50 px-1.5 py-0.5 text-blue-700">Human</span>
          </div>
          <p className="mt-1 text-2xl font-bold text-slate-900">
            {evaluation.human_labelled_records} / {evaluation.golden_set_size}
          </p>
          <p className="text-[11px] text-slate-500">Frozen labels untouched</p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-[10px] font-semibold uppercase text-slate-500">
            <span>Theme Acc (v2)</span>
            <span className="rounded bg-teal-50 px-1.5 py-0.5 text-teal-700">Measured</span>
          </div>
          <p className="mt-1 text-2xl font-bold text-brand-700">
            {pct(v2Eval?.theme?.exact_match_accuracy)}
          </p>
          <p className="text-[11px] text-teal-700">
            Up from {pct(v1Eval?.theme?.exact_match_accuracy)} (v1)
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-[10px] font-semibold uppercase text-slate-500">
            <span>Macro-F1 (v2)</span>
            <span className="rounded bg-teal-50 px-1.5 py-0.5 text-teal-700">Measured</span>
          </div>
          <p className="mt-1 text-2xl font-bold text-brand-700">
            {pct(v2Eval?.theme?.macro_f1)}
          </p>
          <p className="text-[11px] text-slate-500">
            P {pct(v2Eval?.theme?.macro_precision)} · R {pct(v2Eval?.theme?.macro_recall)}
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-[10px] font-semibold uppercase text-slate-500">
            <span>Geography Acc</span>
            <span className="rounded bg-teal-50 px-1.5 py-0.5 text-teal-700">Measured</span>
          </div>
          <p className="mt-1 text-2xl font-bold text-blue-700">
            {pct(v2Eval?.geography_exact_match_accuracy)}
          </p>
          <p className="text-[11px] text-blue-700">
            Up from {pct(v1Eval?.geography_exact_match_accuracy)} (v1)
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-[10px] font-semibold uppercase text-slate-500">
            <span>Quote / Schema</span>
            <span className="rounded bg-teal-50 px-1.5 py-0.5 text-teal-700">Measured</span>
          </div>
          <p className="mt-1 text-2xl font-bold text-slate-900">
            {pct(v2Eval?.quote_exact_fidelity_rate)}
          </p>
          <p className="text-[11px] text-slate-500">
            Schema valid {pct(v2Eval?.schema_validity_rate)}
          </p>
        </div>

        <div className="rounded-xl border border-amber-200 bg-amber-50/50 p-4 shadow-sm">
          <div className="flex items-center justify-between text-[10px] font-semibold uppercase text-amber-800">
            <span>Unsupported Inf.</span>
            <span className="rounded bg-amber-100 px-1.5 py-0.5 text-amber-800">
              {liveClaimMetrics.badgeLabel}
            </span>
          </div>
          <p className="mt-1 text-xl font-bold text-amber-900">
            {liveClaimMetrics.status === "Not evaluated"
              ? "Not evaluated"
              : `${(liveClaimMetrics.unsupportedRate! * 100).toFixed(1)}%`}
          </p>
          <p className="text-[11px] text-amber-800">
            {liveClaimMetrics.status === "Not evaluated"
              ? `${liveClaimMetrics.awaiting} awaiting review`
              : `Partial: ${(liveClaimMetrics.partialRate! * 100).toFixed(1)}% (${liveClaimMetrics.partial}/${liveClaimMetrics.total})${liveClaimMetrics.agentAssisted > 0 ? " · Human pending" : ""}`}
          </p>
        </div>
      </section>

      {/* Main tabbed area */}
      <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 p-4">
          <div className="inline-flex flex-wrap rounded-lg border border-slate-200 bg-slate-50 p-1 text-xs">
            {(
              [
                ["compare", "Before vs After"],
                ["claims", `Claim Review (${liveClaimMetrics.total}/${groq_v2_extractions.length})`],
                ["golden", `Golden Set (${golden_set.length})`],
                ["corrections", `Corrections (${corrections.length})`],
                ["log", "AI Evidence Log"],
              ] as const
            ).map(([id, label]) => (
              <button
                key={id}
                onClick={() => setActiveTab(id)}
                className={`rounded-md px-3 py-1.5 font-medium transition ${
                  activeTab === id
                    ? "bg-brand-600 text-white"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap gap-2">
            {activeTab === "claims" && (
              <>
                <button
                  onClick={saveClaimsToDisk}
                  disabled={savingClaims}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-teal-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-800 disabled:opacity-60"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  {savingClaims ? "Saving…" : "Save to Repo CSV"}
                </button>
                <button
                  onClick={() =>
                    downloadCsv(
                      groq_v2_extractions.map((g) => ({
                        feedback_id: g.feedback_id,
                        prompt_version: g.prompt_version,
                        model: g.model,
                        ai_claim: g.problem_statement || g.root_cause_value,
                        evidence_quote: g.evidence_quote,
                        support_label: claimReviews[g.feedback_id]?.support_label || "",
                        reviewer_note: claimReviews[g.feedback_id]?.reviewer_note || "",
                      })),
                      "claim_verification_reviewed.csv"
                    )
                  }
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <Download className="h-3.5 w-3.5" /> Export CSV
                </button>
              </>
            )}
            {activeTab === "log" && (
              <button
                onClick={() => downloadMd(ai_evidence_log_md, "ai_evidence_log.md")}
                className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
              >
                <Download className="h-3.5 w-3.5" /> Download Evidence Log (.md)
              </button>
            )}
            {activeTab === "golden" && Object.keys(overrides).length > 0 && (
              <button
                onClick={() => {
                  setOverrides({});
                  localStorage.removeItem(OVERRIDE_KEY);
                }}
                className="inline-flex items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800"
              >
                <RotateCcw className="h-3.5 w-3.5" /> Reset Local Overrides
              </button>
            )}
          </div>
        </div>

        {/* Tab 1: Before vs After + Geography Confusion Matrix */}
        {activeTab === "compare" && (
          <div className="space-y-6 p-5">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase text-slate-500">
                  <tr>
                    <th className="px-4 py-2.5">Metric (n=20 Frozen Golden Set)</th>
                    <th className="px-3 py-2.5 text-right">Rule Baseline</th>
                    <th className="px-3 py-2.5 text-right">Groq v1 (120b)</th>
                    <th className="px-3 py-2.5 text-right">Groq v2 (120b · 360/954)</th>
                    <th className="px-3 py-2.5 text-right">Groq v2 (qwen · 590/954)</th>
                    <th className="px-3 py-2.5 text-right">Delta (v1→v2 120b)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {[
                    ["Relevance Accuracy (binary)", baseEval.relevance.accuracy, v1Eval.relevance.accuracy, v2Eval.relevance.accuracy, qwenEval.relevance.accuracy],
                    ["Relevance F1 (binary — NOT overall acc)", baseEval.relevance.f1, v1Eval.relevance.f1, v2Eval.relevance.f1, qwenEval.relevance.f1],
                    ["Theme Exact-Match Accuracy", baseEval.theme.exact_match_accuracy, v1Eval.theme.exact_match_accuracy, v2Eval.theme.exact_match_accuracy, qwenEval.theme.exact_match_accuracy],
                    ["Theme Macro-Precision", baseEval.theme.macro_precision, v1Eval.theme.macro_precision, v2Eval.theme.macro_precision, qwenEval.theme.macro_precision],
                    ["Theme Macro-Recall", baseEval.theme.macro_recall, v1Eval.theme.macro_recall, v2Eval.theme.macro_recall, qwenEval.theme.macro_recall],
                    ["Theme Macro-F1", baseEval.theme.macro_f1, v1Eval.theme.macro_f1, v2Eval.theme.macro_f1, qwenEval.theme.macro_f1],
                    ["Geography Accuracy", baseEval.geography_exact_match_accuracy, v1Eval.geography_exact_match_accuracy, v2Eval.geography_exact_match_accuracy, qwenEval.geography_exact_match_accuracy],
                    ["Continuous Quote Fidelity", null, v1Eval.quote_exact_fidelity_rate, v2Eval.quote_exact_fidelity_rate, qwenEval.quote_exact_fidelity_rate],
                    ["Schema Validity", baseEval.schema_validity_rate, v1Eval.schema_validity_rate, v2Eval.schema_validity_rate, qwenEval.schema_validity_rate],
                  ].map(([name, b, v1, v2, qv]) => {
                    const delta =
                      typeof v1 === "number" && typeof v2 === "number"
                        ? ((v2 - v1) * 100).toFixed(1)
                        : null;
                    return (
                      <tr key={String(name)} className="hover:bg-slate-50">
                        <td className="px-4 py-2.5 font-medium text-slate-800">{name}</td>
                        <td className="px-3 py-2.5 text-right font-mono text-slate-500">
                          {b === null ? "n/a" : pct(b as number)}
                        </td>
                        <td className="px-3 py-2.5 text-right font-mono text-slate-700">
                          {pct(v1 as number)}
                        </td>
                        <td className="px-3 py-2.5 text-right font-mono font-bold text-brand-700">
                          {pct(v2 as number)}
                        </td>
                        <td className="px-3 py-2.5 text-right font-mono font-bold text-blue-700">
                          {pct(qv as number)}
                        </td>
                        <td className="px-3 py-2.5 text-right font-mono font-semibold text-teal-700">
                          {delta === null ? "—" : Number(delta) > 0 ? `+${delta} pts` : `${delta} pts`}
                        </td>
                      </tr>
                    );
                  })}
                  <tr className="bg-amber-50/40">
                    <td className="px-4 py-2.5 font-medium text-amber-900">Unsupported Inference Rate</td>
                    <td className="px-3 py-2.5 text-right text-amber-800">Not evaluated</td>
                    <td className="px-3 py-2.5 text-right text-amber-800">Not evaluated</td>
                    <td className="px-3 py-2.5 text-right font-semibold text-amber-900">
                      {liveClaimMetrics.status === "Not evaluated"
                        ? "Not evaluated"
                        : `${(liveClaimMetrics.unsupportedRate! * 100).toFixed(1)}%`}
                    </td>
                    <td className="px-3 py-2.5 text-right text-[11px] text-amber-800">120b audited</td>
                    <td className="px-3 py-2.5 text-right text-[11px] text-amber-800">
                      {liveClaimMetrics.total === 0
                        ? "Pending review"
                        : `${liveClaimMetrics.unsupported}/${liveClaimMetrics.total} (${liveClaimMetrics.agentAssisted > 0 ? "agent-assisted; human pending" : "human-reviewed"})`}
                    </td>
                  </tr>
                  <tr className="bg-amber-50/20">
                    <td className="px-4 py-2.5 font-medium text-amber-900">Partially Supported Claims Rate</td>
                    <td className="px-3 py-2.5 text-right text-amber-800">Not evaluated</td>
                    <td className="px-3 py-2.5 text-right text-amber-800">Not evaluated</td>
                    <td className="px-3 py-2.5 text-right font-semibold text-amber-900">
                      {liveClaimMetrics.status === "Not evaluated"
                        ? "Not evaluated"
                        : `${(liveClaimMetrics.partialRate! * 100).toFixed(1)}%`}
                    </td>
                    <td className="px-3 py-2.5 text-right text-[11px] text-amber-800">120b audited</td>
                    <td className="px-3 py-2.5 text-right text-[11px] text-amber-800">
                      {liveClaimMetrics.total === 0
                        ? "Pending review"
                        : `${liveClaimMetrics.partial}/${liveClaimMetrics.total} (${liveClaimMetrics.agentAssisted > 0 ? "agent-assisted; human pending" : "human-reviewed"})`}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
              {/* Geography 3x3 Confusion Matrix */}
              <div className="rounded-xl border border-slate-200 p-4">
                <h3 className="text-xs font-semibold text-slate-900">
                  Geography Confusion Matrix — Groq v2 120b (rows=Human, cols=Predicted)
                </h3>
                <p className="mt-0.5 text-[11px] text-slate-500">
                  0 false positives on both models. <code>qwen/qwen3.8-27b</code> (90.0%): India <strong>5/6</strong> (1 Unknown) · Global/other <strong>1/2</strong> (1 Unknown) · Unknown <strong>12/12</strong>.
                </p>
                <div className="mt-3 overflow-x-auto">
                  <table className="w-full border-collapse text-center text-xs">
                    <thead>
                      <tr className="bg-slate-50 text-[11px] font-semibold text-slate-600">
                        <th className="border border-slate-200 px-3 py-2 text-left">Actual \ Pred</th>
                        {geoLabels.map((lbl) => (
                          <th key={lbl} className="border border-slate-200 px-3 py-2">{lbl}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {geoLabels.map((rowLbl) => (
                        <tr key={rowLbl}>
                          <td className="border border-slate-200 bg-slate-50 px-3 py-2 text-left font-semibold text-slate-700">
                            {rowLbl}
                          </td>
                          {geoLabels.map((colLbl) => {
                            const val = v2GeoCm?.[rowLbl]?.[colLbl] ?? 0;
                            const isDiag = rowLbl === colLbl;
                            return (
                              <td
                                key={colLbl}
                                className={`border border-slate-200 px-3 py-2 font-mono font-bold ${
                                  isDiag && val > 0
                                    ? "bg-teal-50 text-teal-800"
                                    : val > 0
                                    ? "bg-orange-50 text-orange-800"
                                    : "text-slate-300"
                                }`}
                              >
                                {val}
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Confidence vs Accuracy transparency note */}
              <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs leading-relaxed text-slate-700">
                <div className="flex items-center gap-2 font-semibold text-slate-900">
                  <AlertCircle className="h-4 w-4 text-purple-600" />
                  Measured Accuracy vs Model Confidence
                </div>
                <p>
                  Mean model-reported confidence (Groq v2):{" "}
                  <span className="rounded-full bg-purple-100 px-2 py-0.5 font-mono font-semibold text-purple-900">
                    {evaluation.model_reported_mean_confidence_v2
                      ? `${(evaluation.model_reported_mean_confidence_v2 * 100).toFixed(1)}%`
                      : "Pending"}
                  </span>{" "}
                  vs actual Theme Accuracy:{" "}
                  <span className="rounded-full bg-teal-100 px-2 py-0.5 font-mono font-semibold text-teal-900">
                    {pct(v2Eval?.theme?.exact_match_accuracy)}
                  </span>
                  . Model confidence is <strong>not</strong> calibrated probability and must never be
                  reported as accuracy.
                </p>
                <p className="text-[11px] text-slate-500">
                  <strong>Sample-size caveat:</strong> {evaluation.caveat} One record = 5.0% shift.
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Genuine Human Claim-Level Unsupported Inference Workbench */}
        {activeTab === "claims" && (
          <div className="space-y-4 p-4">
            {saveMsg && (
              <div
                className={`rounded-lg border px-3 py-2 text-xs font-medium ${
                  saveMsg.ok
                    ? "border-teal-200 bg-teal-50 text-teal-900"
                    : "border-orange-200 bg-orange-50 text-orange-900"
                }`}
              >
                {saveMsg.text}
              </div>
            )}
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-950">
              <strong>Formula:</strong>{" "}
              <code>Unsupported inference rate = Unsupported ÷ Total evaluated × 100</code>{" "}
              (Partially supported reported separately).
              <br />
              <strong>Status:</strong>{" "}
              <span className="font-semibold">{liveClaimMetrics.provenanceLabel}</span>{" "}
              {liveClaimMetrics.total === 0
                ? "— label at least one AI claim below to compute genuine rates (never a fake 0%)."
                : `— Supported: ${liveClaimMetrics.supported}, Partially supported: ${liveClaimMetrics.partial} (${(liveClaimMetrics.partialRate! * 100).toFixed(1)}%), Unsupported: ${liveClaimMetrics.unsupported} (${(liveClaimMetrics.unsupportedRate! * 100).toFixed(1)}%), Unable to determine: ${liveClaimMetrics.unable}.`}
              {liveClaimMetrics.agentAssisted > 0 && (
                <span className="mt-1 block text-[11px] text-amber-900">
                  Not a completed human audit: remove the <code>[agent-assisted audit]</code> tag
                  from <code>reviewer_note</code> only after personally checking each claim against
                  the original source text, then click <strong>Save to Repo CSV</strong>.
                </span>
              )}
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase text-slate-500">
                  <tr>
                    <th className="px-3 py-2.5">ID</th>
                    <th className="px-3 py-2.5">Groq v2 AI Claim &amp; Root Cause</th>
                    <th className="px-3 py-2.5">Quote / Geo Evidence</th>
                    <th className="px-3 py-2.5">Human Support Label</th>
                    <th className="px-3 py-2.5">Reviewer Note</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {groq_v2_extractions.map((g) => {
                    const st = claimReviews[g.feedback_id] || { support_label: "", reviewer_note: "" };
                    return (
                      <tr key={g.feedback_id} className="align-top">
                        <td className="whitespace-nowrap px-3 py-3">
                          <Link
                            href={`/explorer?id=${g.feedback_id}`}
                            className="inline-flex items-center gap-1 font-mono font-semibold text-brand-700 hover:underline"
                          >
                            {g.feedback_id} <ExternalLink className="h-3 w-3" />
                          </Link>
                          <div className="mt-0.5 text-[10px] text-purple-700">
                            conf {g.confidence}
                          </div>
                        </td>
                        <td className="max-w-xs px-3 py-3 text-slate-700">
                          <p className="font-medium text-slate-900">
                            {g.problem_statement || "(No problem — positive/informational)"}
                          </p>
                          <p className="mt-1 text-[11px] text-slate-500">
                            RC ({g.root_cause_status}): {g.root_cause_value || "none"}
                          </p>
                        </td>
                        <td className="max-w-xs px-3 py-3 text-[11px]">
                          <p className="italic text-slate-600">&ldquo;{g.evidence_quote}&rdquo;</p>
                          <p className={`mt-1 font-medium ${g.quote_exact_match === "True" ? "text-teal-700" : "text-orange-700"}`}>
                            Quote exact: {g.quote_exact_match} · Geo: {g.country} ({g.geography_evidence})
                          </p>
                        </td>
                        <td className="px-3 py-3">
                          <select
                            value={st.support_label}
                            onChange={(e) =>
                              updateClaim(g.feedback_id, { support_label: e.target.value as SupportLabel })
                            }
                            className="rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                          >
                            <option value="">Awaiting review…</option>
                            <option value="supported">Supported by evidence</option>
                            <option value="partially_supported">Partially supported</option>
                            <option value="unsupported">Unsupported</option>
                            <option value="unable_to_determine">Unable to determine</option>
                          </select>
                        </td>
                        <td className="px-3 py-3">
                          <input
                            type="text"
                            value={st.reviewer_note}
                            onChange={(e) =>
                              updateClaim(g.feedback_id, { reviewer_note: e.target.value })
                            }
                            placeholder="Optional note…"
                            className="w-36 rounded border border-slate-200 px-2 py-1 text-xs"
                          />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Tab 3: Golden Set */}
        {activeTab === "golden" && (
          <div className="overflow-x-auto">
            <div className="border-b border-slate-100 bg-blue-50/60 px-4 py-2 text-[11px] text-blue-900">
              Official file <code>evaluation/golden_set.csv</code> is frozen &amp; unchanged. Edits
              below are saved locally in your browser as <strong>manual reviewer overrides</strong>.
            </div>
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2.5">ID</th>
                  <th className="px-4 py-2.5">Verbatim Excerpt</th>
                  <th className="px-3 py-2.5">Human vs Groq v2 Theme</th>
                  <th className="px-3 py-2.5">Status</th>
                  <th className="px-3 py-2.5 text-right">Edit</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {effectiveGolden.map((r) => {
                  const g2 = groq_v2_extractions.find((x) => x.feedback_id === r.feedback_id);
                  const isEditing = editingId === r.feedback_id;
                  const themeOk = g2?.theme === r.human_theme;
                  const geoOk = g2?.country === r.human_country;
                  return (
                    <tr key={r.feedback_id} className={`align-top ${r.isOverridden ? "bg-blue-50/40" : ""}`}>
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
                        <p className="mt-1 text-[11px] text-slate-500">{r.label_rationale}</p>
                      </td>
                      <td className="px-3 py-3 text-[11px]">
                        {isEditing ? (
                          <div className="space-y-1">
                            <select
                              value={r.human_theme}
                              onChange={(e) => updateOverride(r.feedback_id, { human_theme: e.target.value })}
                              className="w-full rounded border border-blue-300 bg-white px-1.5 py-1"
                            >
                              {THEME_OPTIONS.map((t) => <option key={t} value={t}>{t}</option>)}
                            </select>
                            <select
                              value={r.human_country}
                              onChange={(e) => updateOverride(r.feedback_id, { human_country: e.target.value })}
                              className="w-full rounded border border-blue-300 bg-white px-1.5 py-1"
                            >
                              <option value="India">India</option>
                              <option value="Global/other">Global/other</option>
                              <option value="Unknown">Unknown</option>
                            </select>
                          </div>
                        ) : (
                          <>
                            <div>Human: <code className="rounded bg-blue-50 px-1 text-blue-800">{r.human_theme}</code> ({r.human_country})</div>
                            <div className="mt-1">Groq v2: <code className="rounded bg-slate-100 px-1 text-slate-800">{g2?.theme || "—"}</code> ({g2?.country || "—"})</div>
                          </>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3">
                        {themeOk && geoOk ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2 py-0.5 text-[11px] font-medium text-teal-800 ring-1 ring-teal-200">
                            <CheckCircle2 className="h-3 w-3" /> Match
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 rounded-full bg-orange-50 px-2 py-0.5 text-[11px] font-medium text-orange-800 ring-1 ring-orange-200">
                            <ShieldAlert className="h-3 w-3" /> {!themeOk ? "Theme" : ""}{!themeOk && !geoOk ? "+" : ""}{!geoOk ? "Geo" : ""} diff
                          </span>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 text-right">
                        <button
                          onClick={() => setEditingId(isEditing ? null : r.feedback_id)}
                          className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-semibold ${
                            isEditing ? "bg-brand-600 text-white" : "border border-slate-200 bg-white text-slate-700"
                          }`}
                        >
                          <Pencil className="h-3 w-3" /> {isEditing ? "Done" : "Override"}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Tab 4: Real Corrections */}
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
                    <span className="font-semibold text-orange-800">Before: </span>
                    {c.initial_system_output}
                  </div>
                  <div className="rounded-lg border border-teal-200 bg-teal-50/70 p-2.5">
                    <span className="font-semibold text-teal-800">Corrected: </span>
                    {c.corrected_label}
                  </div>
                </div>
                <p className="mt-2 text-slate-600"><strong>Reason:</strong> {c.reason}</p>
              </div>
            ))}
          </div>
        )}

        {/* Tab 5: Standalone AI Evidence Log */}
        {activeTab === "log" && (
          <div className="p-5">
            <div className="mb-3 flex items-center gap-2 text-xs font-semibold text-slate-700">
              <FileText className="h-4 w-4 text-brand-600" />
              docs/ai_evidence_log.md
            </div>
            <pre className="max-h-[540px] overflow-y-auto whitespace-pre-wrap rounded-xl border border-slate-200 bg-slate-50 p-5 font-sans text-xs leading-relaxed text-slate-800">
              {ai_evidence_log_md}
            </pre>
          </div>
        )}
      </section>

      {/* Versioned Prompts */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-semibold text-slate-900">
            Versioned Prompt Specifications (v2.0)
          </h3>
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
      </section>
    </div>
  );
}
