"use client";

import React, { useState } from "react";
import { Download, FlaskConical, Play, ShieldCheck, Sparkles, Upload } from "lucide-react";
import { runRuleBasedPreview, type AnalysisOutput } from "@/lib/classifier";

const SAMPLES = [
  {
    label: "Simplify Debts confusion",
    text: "Our Goa trip had 12 expenses and Simplify Debts told me to pay someone who never paid for my dinner. I don't understand who I actually owe! Call me at 9876543210 or UPI rahul@okaxis.",
  },
  {
    label: "UPI feature request (not root cause!)",
    text: "Please add direct UPI and GPay payment button inside the app so I can pay my flatmates faster in Bengaluru.",
  },
  {
    label: "Lack of money (not coordination)",
    text: "I know I owe ₹3,500 to my friend for rent split, just waiting for my salary day on the 1st before sending it.",
  },
  {
    label: "Partial payment recording",
    text: "Good app till now, please add a payback option (partial payment) in the add expense menu so it can be categorised correctly.",
  },
];

interface BatchRow {
  source: string;
  date: string;
  public_url: string;
  redacted_text: string;
  pii_removed: number;
  relevant: boolean;
  theme: string;
  journey_stage: string;
  country: string;
}

function parseCsvLine(line: string): string[] {
  const out: string[] = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === "," && !inQuotes) {
      out.push(cur);
      cur = "";
    } else {
      cur += ch;
    }
  }
  out.push(cur);
  return out;
}

export default function TesterPage() {
  const [tab, setTab] = useState<"single" | "batch">("single");
  const [input, setInput] = useState(SAMPLES[0].text);
  const [result, setResult] = useState<AnalysisOutput | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [batchRows, setBatchRows] = useState<BatchRow[]>([]);
  const [batchName, setBatchName] = useState("");

  const runTest = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: input }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || "Analysis failed.");
        return;
      }
      setResult(data);
    } catch {
      setError("Network error while contacting /api/analyze.");
    } finally {
      setLoading(false);
    }
  };

  const handleCsvUpload = async (file: File | undefined) => {
    if (!file) return;
    setError("");
    const text = await file.text();
    const lines = text.split(/\r?\n/).filter((ln) => ln.trim().length > 0);
    if (lines.length < 2) {
      setError("CSV needs a header row plus at least one feedback row.");
      return;
    }
    const headers = parseCsvLine(lines[0]).map((h) => h.trim().toLowerCase());
    const textIdx = headers.findIndex((h) =>
      ["review_text", "text", "feedback", "comment", "body"].includes(h)
    );
    const srcIdx = headers.findIndex((h) => h === "source");
    const dateIdx = headers.findIndex((h) => h === "date");
    const urlIdx = headers.findIndex((h) => ["public_url", "url", "link"].includes(h));

    if (textIdx === -1) {
      setError("CSV must include a 'review_text' or 'text' column.");
      return;
    }

    const parsed: BatchRow[] = [];
    for (let i = 1; i < Math.min(lines.length, 201); i++) {
      const cols = parseCsvLine(lines[i]);
      const raw = (cols[textIdx] || "").trim();
      if (raw.length < 5) continue;
      const out = runRuleBasedPreview(raw);
      parsed.push({
        source: srcIdx >= 0 ? cols[srcIdx] || "Uploaded CSV" : "Uploaded CSV",
        date: dateIdx >= 0 ? cols[dateIdx] || "unknown" : "unknown",
        public_url: urlIdx >= 0 ? cols[urlIdx] || "" : "",
        redacted_text: out.redacted_text,
        pii_removed: out.pii_items_redacted,
        relevant: out.structured.relevant,
        theme: out.structured.theme,
        journey_stage: out.structured.journey_stage,
        country: out.structured.country,
      });
    }
    setBatchName(file.name);
    setBatchRows(parsed);
  };

  const downloadSampleCsv = () => {
    const sample = [
      "source,date,review_text,public_url",
      '"Reddit","2026-12-10","Flatmate keeps delaying Rs 4000 settlement saying expenses are pending to add. Contact 9876543210.","https://www.reddit.com/example1"',
      '"Play Store","2026-12-15","Simplify Debts confused everyone in our Goa trip — why am I paying someone else?","https://play.google.com/example2"',
      '"App Store","2026-12-18","Please add direct UPI button to pay friends inside the app.","https://apps.apple.com/example3"',
    ].join("\n");
    const blob = new Blob([sample], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "sample_feedback_upload.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const exportBatchResults = () => {
    const headers = ["source", "date", "relevant", "theme", "journey_stage", "country", "pii_removed", "redacted_text", "public_url"];
    const esc = (v: unknown) => `"${String(v ?? "").replaceAll('"', '""')}"`;
    const csv = [
      headers.join(","),
      ...batchRows.map((r) => headers.map((h) => esc((r as unknown as Record<string, unknown>)[h])).join(",")),
    ].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `classified_${batchName || "feedback.csv"}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 rounded-xl border border-brand-200 bg-brand-50/60 p-4 sm:flex-row sm:items-center">
        <div className="text-xs leading-relaxed text-slate-700">
          <div className="flex items-center gap-2 font-semibold text-brand-900">
            <FlaskConical className="h-4 w-4 text-brand-700" />
            Live Discovery Workflow Tester
          </div>
          <p className="mt-1">
            Test single reviews via <code className="rounded bg-white px-1">/api/analyze</code>{" "}
            (Groq LLM when configured) or batch-upload any public feedback CSV with automatic PII
            redaction.
          </p>
        </div>
        <div className="inline-flex shrink-0 rounded-lg border border-brand-200 bg-white p-1 text-xs">
          <button
            onClick={() => setTab("single")}
            className={`rounded-md px-3 py-1.5 font-medium ${tab === "single" ? "bg-brand-600 text-white" : "text-slate-600"}`}
          >
            Single Record
          </button>
          <button
            onClick={() => setTab("batch")}
            className={`rounded-md px-3 py-1.5 font-medium ${tab === "batch" ? "bg-brand-600 text-white" : "text-slate-600"}`}
          >
            Batch CSV Upload
          </button>
        </div>
      </div>

      {tab === "single" ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-sm font-semibold text-slate-900">1. Input Public Feedback</h2>
            <p className="mb-3 text-xs text-slate-500">
              Try a sample (includes synthetic test phone/UPI to verify redaction!) or paste your own.
            </p>
            <div className="mb-3 flex flex-wrap gap-1.5">
              {SAMPLES.map((s) => (
                <button
                  key={s.label}
                  type="button"
                  onClick={() => setInput(s.text)}
                  className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:border-brand-400 hover:bg-brand-50"
                >
                  {s.label}
                </button>
              ))}
            </div>
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              rows={7}
              className="w-full rounded-xl border border-slate-300 p-3 text-sm text-slate-800 outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
              placeholder="Paste a Splitwise review, Reddit comment, or forum quote…"
            />
            {error && (
              <div className="mt-3 rounded-lg border border-orange-200 bg-orange-50 px-3 py-2 text-xs text-orange-800">
                {error}
              </div>
            )}
            <button
              type="button"
              disabled={loading}
              onClick={runTest}
              className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-700 disabled:opacity-60"
            >
              <Play className="h-4 w-4" />
              {loading ? "Running Redaction & Extraction…" : "Run Discovery Workflow"}
            </button>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="mb-3 flex items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-slate-900">2. Pipeline Output</h2>
              {result && (
                <span
                  className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                    result.mode === "groq_llm"
                      ? "bg-teal-50 text-teal-800 ring-1 ring-teal-200"
                      : "bg-amber-50 text-amber-800 ring-1 ring-amber-200"
                  }`}
                >
                  <Sparkles className="h-3 w-3" />
                  {result.mode === "groq_llm" ? "Groq LLM Live" : "Rule-Based Preview"}
                </span>
              )}
            </div>
            {!result ? (
              <div className="flex h-72 flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50 text-center text-xs text-slate-500">
                <Sparkles className="mb-2 h-6 w-6 text-slate-300" />
                Click <strong>Run Discovery Workflow</strong> to inspect PII redaction and structured JSON extraction.
              </div>
            ) : (
              <div className="space-y-4">
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                  <div className="mb-1 flex items-center gap-1.5 font-semibold text-slate-700">
                    <ShieldCheck className="h-3.5 w-3.5 text-teal-600" />
                    Redacted Input ({result.pii_items_redacted} PII item(s) stripped)
                  </div>
                  <p className="text-slate-600">{result.redacted_text}</p>
                </div>
                <pre className="max-h-72 overflow-auto rounded-xl bg-slate-900 p-4 font-mono text-[11px] leading-relaxed text-teal-100">
                  {JSON.stringify(result.structured, null, 2)}
                </pre>
                <p className="text-[11px] text-slate-500">{result.note}</p>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="space-y-5">
          <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center shadow-sm">
            <Upload className="mx-auto h-8 w-8 text-brand-600" />
            <h2 className="mt-2 text-sm font-semibold text-slate-900">
              Upload Public Feedback CSV (up to 200 rows)
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              Requires a <code className="rounded bg-slate-100 px-1">review_text</code> or{" "}
              <code className="rounded bg-slate-100 px-1">text</code> column (plus optional{" "}
              <code className="rounded bg-slate-100 px-1">source</code>,{" "}
              <code className="rounded bg-slate-100 px-1">date</code>,{" "}
              <code className="rounded bg-slate-100 px-1">public_url</code>). Runs locally in
              browser preview mode with PII redaction.
            </p>
            <div className="mt-4 flex flex-wrap justify-center gap-3">
              <label className="cursor-pointer rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700">
                Choose CSV File
                <input
                  type="file"
                  accept=".csv,text/csv"
                  className="hidden"
                  onChange={(e) => handleCsvUpload(e.target.files?.[0])}
                />
              </label>
              <button
                type="button"
                onClick={downloadSampleCsv}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                <Download className="h-3.5 w-3.5" /> Download Sample CSV
              </button>
            </div>
            {error && <p className="mt-3 text-xs text-orange-700">{error}</p>}
          </div>

          {batchRows.length > 0 && (
            <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-5 py-3">
                <p className="text-xs font-semibold text-slate-800">
                  Processed {batchRows.length} row(s) from <code>{batchName}</code>
                </p>
                <button
                  onClick={exportBatchResults}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
                >
                  <Download className="h-3.5 w-3.5" /> Export Classified CSV
                </button>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase text-slate-500">
                    <tr>
                      <th className="px-4 py-2.5">Source / Date</th>
                      <th className="px-4 py-2.5">Redacted Text</th>
                      <th className="px-3 py-2.5">Theme</th>
                      <th className="px-3 py-2.5">Rel</th>
                      <th className="px-3 py-2.5">Geo</th>
                      <th className="px-3 py-2.5 text-right">PII</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {batchRows.map((r, i) => (
                      <tr key={i} className="align-top">
                        <td className="whitespace-nowrap px-4 py-3 text-[11px] text-slate-600">
                          <div className="font-semibold text-slate-800">{r.source}</div>
                          <div>{r.date}</div>
                        </td>
                        <td className="max-w-md px-4 py-3 text-slate-700">{r.redacted_text}</td>
                        <td className="whitespace-nowrap px-3 py-3">
                          <span className="rounded bg-brand-50 px-2 py-0.5 text-[11px] font-medium text-brand-800">
                            {r.theme}
                          </span>
                        </td>
                        <td className="whitespace-nowrap px-3 py-3">{r.relevant ? "Yes" : "No"}</td>
                        <td className="whitespace-nowrap px-3 py-3">{r.country}</td>
                        <td className="whitespace-nowrap px-3 py-3 text-right font-mono">{r.pii_removed}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
