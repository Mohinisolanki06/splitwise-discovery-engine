"use client";

import React from "react";
import Link from "next/link";
import { Download, FileText, Terminal } from "lucide-react";
import { dashboardData } from "@/lib/data";
import validatedEvidence from "@/data/validated_evidence.json";

const ID_LINK_RE = /\[(GP\d{4}|AS\d{4}|HN\d{4})\]/g;

function renderTextWithClickableIds(text: string) {
  const parts: React.ReactNode[] = [];
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  ID_LINK_RE.lastIndex = 0;
  while ((match = ID_LINK_RE.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    const id = match[1];
    parts.push(
      <Link
        key={`${id}-${match.index}`}
        href={`/explorer?id=${id}`}
        className="mx-0.5 inline-flex rounded bg-brand-50 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-brand-700 ring-1 ring-inset ring-brand-200 hover:bg-brand-100"
      >
        {id}
      </Link>
    );
    lastIndex = match.index + match[0].length;
  }
  if (lastIndex < text.length) parts.push(text.slice(lastIndex));
  return parts;
}

function CitationChip({ id }: { id: string }) {
  return (
    <Link
      href={`/explorer?id=${id}`}
      className="inline-flex rounded bg-white px-1.5 py-0.5 font-mono text-[11px] font-semibold text-brand-700 ring-1 ring-inset ring-brand-200 hover:bg-brand-50"
    >
      {id}
    </Link>
  );
}

export default function InsightsPage() {
  const { totals, theme_summary, sources_status, collection_log } = dashboardData;

  const downloadFile = (content: string, filename: string, mime: string) => {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* Export banner */}
      <section className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center">
        <div>
          <h2 className="text-sm font-semibold text-slate-900">
            9 Discovery Questions Synthesis &amp; Evidence Exports
          </h2>
          <p className="text-xs text-slate-500">
            Every cited ID badge below is clickable — jump straight to the exact verbatim record
            in Data Explorer.
          </p>
        </div>
        <div className="flex shrink-0 flex-wrap gap-2">
          <button
            onClick={() =>
              downloadFile(
                validatedEvidence.discovery_9_questions_md,
                "discovery_9_questions.md",
                "text/markdown;charset=utf-8;"
              )
            }
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-brand-700"
          >
            <Download className="h-3.5 w-3.5" /> Download 9-Question Report (.md)
          </button>
          <button
            onClick={() =>
              downloadFile(
                JSON.stringify(
                  {
                    generated_at: dashboardData.generated_at,
                    totals,
                    theme_summary,
                    sources_status,
                    evaluation_summary: validatedEvidence.evaluation,
                  },
                  null,
                  2
                ),
                "splitwise_discovery_evidence.json",
                "application/json"
              )
            }
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <FileText className="h-3.5 w-3.5" /> Download JSON Bundle
          </button>
        </div>
      </section>

      {/* Key takeaways with clickable evidence chips */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-slate-900">
          Key Takeaways From Verbatim Analysis (Ready for Part 3 Interviews)
        </h3>
        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="rounded-lg border border-teal-200 bg-teal-50/50 p-4 text-xs leading-relaxed">
            <p className="font-semibold text-teal-900">
              1. Why &ldquo;Open &gt;7 Days&rdquo; Isn&apos;t Always a Failure
            </p>
            <p className="mt-1.5 text-slate-700">
              Couples intentionally batch until a threshold (<CitationChip id="AS0500" />:
              &ldquo;deficit is &gt;$1,000&rdquo;) and flatmates tally monthly (
              <CitationChip id="AS0058" />). Product metrics must separate intentional cycles from
              friction-driven delays.
            </p>
          </div>
          <div className="rounded-lg border border-blue-200 bg-blue-50/50 p-4 text-xs leading-relaxed">
            <p className="font-semibold text-blue-900">
              2. Balance Opacity &amp; Label Confusion Block Settlement
            </p>
            <p className="mt-1.5 text-slate-700">
              Users distrust indirect/custom balances (<CitationChip id="GP0273" />{" "}
              <CitationChip id="GP0208" />), confuse &ldquo;your share&rdquo; with &ldquo;amount
              owed&rdquo; (<CitationChip id="AS0246" />), and report manual math mismatches (
              <CitationChip id="AS0082" />: ₹2,700 vs ₹2,300).
            </p>
          </div>
          <div className="rounded-lg border border-amber-200 bg-amber-50/50 p-4 text-xs leading-relaxed">
            <p className="font-semibold text-amber-900">
              3. External Payment Recording &amp; History Gaps
            </p>
            <p className="mt-1.5 text-slate-700">
              People settle outside the app (UPI/Venmo/cash), struggle to find{" "}
              <em>Record a payment</em> (<CitationChip id="GP0224" />), lack partial/item-level
              payback flows (<CitationChip id="GP0005" /> <CitationChip id="GP0265" />), and worry
              about losing settled history (<CitationChip id="AS0163" />).
            </p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs leading-relaxed">
            <p className="font-semibold text-slate-900">
              4. Users Already Paste Messy Notes Into AI
            </p>
            <p className="mt-1.5 text-slate-700">
              Review <CitationChip id="AS0326" /> literally says:{" "}
              <em>
                &ldquo;write down the expenses with name and involvement on a notepad and give it
                to chatgpt.&rdquo;
              </em>{" "}
              — organic validation for a messy-input AI workflow MVP.
            </p>
          </div>
        </div>
      </section>

      {/* Full 9-question synthesis with clickable citations */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-semibold text-slate-900">
          Full 9 Discovery Questions Synthesis (clickable citations)
        </h3>
        <div className="max-h-[540px] overflow-y-auto whitespace-pre-wrap rounded-xl border border-slate-200 bg-slate-50 p-5 text-xs leading-relaxed text-slate-800">
          {renderTextWithClickableIds(validatedEvidence.discovery_9_questions_md)}
        </div>
      </section>

      {/* Raw collection log */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-3 flex items-center gap-2">
          <Terminal className="h-4 w-4 text-slate-600" />
          <h3 className="text-sm font-semibold text-slate-900">Raw Collection Audit Log</h3>
        </div>
        <pre className="max-h-52 overflow-auto rounded-xl bg-slate-900 p-4 font-mono text-[11px] leading-relaxed text-slate-200">
          {collection_log.length ? collection_log.join("\n") : "No collection log entries found."}
        </pre>
      </section>
    </div>
  );
}
