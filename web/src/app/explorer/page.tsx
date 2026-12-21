"use client";

import React, { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  ChevronLeft,
  ChevronRight,
  Download,
  ExternalLink,
  RotateCcw,
  Search,
  X,
} from "lucide-react";
import { JOURNEY_STAGE_LABELS, dashboardData } from "@/lib/data";
import type { FeedbackRecord } from "@/lib/types";
import { GeoBadge, RelevanceBadge, SentimentBadge } from "@/components/Badges";

const PAGE_SIZE = 25;

function ExplorerContent() {
  const searchParams = useSearchParams();
  const initialTheme = searchParams.get("theme") || "all";
  const initialSegment = searchParams.get("segment") || "all";
  const initialId = searchParams.get("id") || "";

  const [query, setQuery] = useState("");
  const [source, setSource] = useState("all");
  const [country, setCountry] = useState("all");
  const [relevance, setRelevance] = useState("all");
  const [theme, setTheme] = useState(initialTheme);
  const [sentiment, setSentiment] = useState("all");
  const [segment, setSegment] = useState(initialSegment);
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<FeedbackRecord | null>(null);

  useEffect(() => {
    if (!initialId) return;
    const match = dashboardData.records.find(
      (r) => r.id.toLowerCase() === initialId.toLowerCase()
    );
    if (match) setSelected(match);
  }, [initialId]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return dashboardData.records.filter((r) => {
      if (source !== "all" && r.source !== source) return false;
      if (country !== "all" && r.country !== country) return false;
      if (relevance !== "all" && r.relevance !== relevance) return false;
      if (theme !== "all" && !r.themes.includes(theme)) return false;
      if (sentiment !== "all" && r.sentiment !== sentiment) return false;
      if (segment !== "all" && !r.segments.includes(segment)) return false;
      if (q) {
        const hay = `${r.id} ${r.title} ${r.text} ${r.source_detail}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [query, source, country, relevance, theme, sentiment, segment]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const paged = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  const resetFilters = () => {
    setQuery("");
    setSource("all");
    setCountry("all");
    setRelevance("all");
    setTheme("all");
    setSentiment("all");
    setSegment("all");
    setPage(1);
  };

  const exportCsv = () => {
    const headers = [
      "id",
      "source",
      "date",
      "rating",
      "country",
      "relevance",
      "primary_theme",
      "sentiment",
      "title",
      "text",
      "public_url",
    ];
    const escape = (v: unknown) => `"${String(v ?? "").replaceAll('"', '""')}"`;
    const rows = [
      headers.join(","),
      ...filtered.map((r) =>
        headers.map((h) => escape((r as unknown as Record<string, unknown>)[h])).join(",")
      ),
    ];
    const blob = new Blob([rows.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `splitwise_filtered_feedback_${filtered.length}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const segmentOptions = [
    "Flatmates / Roommates",
    "Travel Groups",
    "Couples / Partners",
    "Colleagues / Office",
    "Friends",
    "Family",
    "Unknown",
  ];

  return (
    <div className="space-y-4">
      {/* Filter bar */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setPage(1);
              }}
              placeholder="Search exact quotes, IDs (e.g., GP0222, AS0027, simplify debts, gpay)…"
              className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
            />
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={resetFilters}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              <RotateCcw className="h-3.5 w-3.5" /> Reset
            </button>
            <button
              onClick={exportCsv}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3 py-2 text-xs font-semibold text-white hover:bg-brand-700"
            >
              <Download className="h-3.5 w-3.5" /> Export CSV ({filtered.length})
            </button>
          </div>
        </div>

        <div className="mt-3 grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
          <select
            value={source}
            onChange={(e) => { setSource(e.target.value); setPage(1); }}
            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700"
          >
            <option value="all">All Sources</option>
            <option value="Apple App Store">Apple App Store</option>
            <option value="Google Play">Google Play</option>
            <option value="Public Forum (Hacker News)">Hacker News</option>
          </select>

          <select
            value={country}
            onChange={(e) => { setCountry(e.target.value); setPage(1); }}
            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700"
          >
            <option value="all">All Geography</option>
            <option value="India">India (explicit)</option>
            <option value="Global/other">Global / other</option>
            <option value="Unknown">Unknown</option>
          </select>

          <select
            value={relevance}
            onChange={(e) => { setRelevance(e.target.value); setPage(1); }}
            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700"
          >
            <option value="all">All Relevance</option>
            <option value="relevant">Relevant (Settlement)</option>
            <option value="partially_relevant">Partially Relevant</option>
            <option value="irrelevant">Irrelevant</option>
          </select>

          <select
            value={theme}
            onChange={(e) => { setTheme(e.target.value); setPage(1); }}
            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700"
          >
            <option value="all">All Themes</option>
            {dashboardData.theme_summary.map((t) => (
              <option key={t.key} value={t.key}>
                {t.label} ({t.unique_records})
              </option>
            ))}
          </select>

          <select
            value={sentiment}
            onChange={(e) => { setSentiment(e.target.value); setPage(1); }}
            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700"
          >
            <option value="all">All Sentiment</option>
            <option value="positive">Positive</option>
            <option value="neutral">Neutral</option>
            <option value="negative">Negative</option>
          </select>

          <select
            value={segment}
            onChange={(e) => { setSegment(e.target.value); setPage(1); }}
            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700"
          >
            <option value="all">All Segments</option>
            {segmentOptions.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Results count */}
      <div className="flex items-center justify-between text-xs text-slate-500">
        <span>
          Showing <strong className="text-slate-800">{filtered.length}</strong> of{" "}
          {dashboardData.totals.total_records} unique verbatim records · Click any row to inspect full quote & metadata
        </span>
        <span>
          Page {safePage} of {totalPages}
        </span>
      </div>

      {/* Data table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-3">ID / Date</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">Verbatim Excerpt</th>
                <th className="px-4 py-3">Theme</th>
                <th className="px-4 py-3">Relevance</th>
                <th className="px-4 py-3">Sentiment</th>
                <th className="px-4 py-3">Geo</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {paged.map((r) => (
                <tr
                  key={r.id}
                  onClick={() => setSelected(r)}
                  className="cursor-pointer transition hover:bg-brand-50/40"
                >
                  <td className="whitespace-nowrap px-4 py-3 align-top">
                    <div className="font-mono font-semibold text-slate-900">{r.id}</div>
                    <div className="text-[11px] text-slate-500">{r.date}</div>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 align-top">
                    <div className="font-medium text-slate-700">
                      {r.source.replace("Public Forum (Hacker News)", "Hacker News")}
                    </div>
                    <div className="text-[11px] text-slate-500">
                      {r.rating ? `${r.rating} ★` : "No rating"}
                      {r.storefront ? ` · ${r.storefront}` : ""}
                    </div>
                  </td>
                  <td className="max-w-md px-4 py-3 align-top">
                    {r.title && (
                      <p className="mb-0.5 line-clamp-1 font-semibold text-slate-800">{r.title}</p>
                    )}
                    <p className="line-clamp-2 text-slate-600">{r.text}</p>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 align-top">
                    <span className="inline-flex rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
                      {dashboardData.theme_labels[r.primary_theme] || r.primary_theme}
                    </span>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 align-top">
                    <RelevanceBadge relevance={r.relevance} />
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 align-top">
                    <SentimentBadge sentiment={r.sentiment} />
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 align-top">
                    <GeoBadge country={r.country} />
                  </td>
                </tr>
              ))}
              {paged.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-4 py-12 text-center text-sm text-slate-500">
                    No records match your filters. Try resetting filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="flex items-center justify-between border-t border-slate-200 bg-slate-50 px-4 py-2.5">
          <button
            disabled={safePage <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            <ChevronLeft className="h-3.5 w-3.5" /> Previous
          </button>
          <span className="text-xs text-slate-600">
            Page <strong>{safePage}</strong> of <strong>{totalPages}</strong>
          </span>
          <button
            disabled={safePage >= totalPages}
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            Next <ChevronRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Record inspection drawer */}
      {selected && (
        <div className="fixed inset-0 z-50 flex justify-end">
          <div
            className="fixed inset-0 bg-slate-900/35 backdrop-blur-[1px]"
            onClick={() => setSelected(null)}
          />
          <aside className="relative z-10 flex h-full w-full max-w-lg flex-col bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
              <div>
                <p className="font-mono text-xs font-semibold text-brand-700">{selected.id}</p>
                <h3 className="text-base font-bold text-slate-900">{selected.source}</h3>
              </div>
              <button
                onClick={() => setSelected(null)}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="flex-1 space-y-5 overflow-y-auto p-6 text-xs">
              <div className="flex flex-wrap gap-2">
                <RelevanceBadge relevance={selected.relevance} />
                <SentimentBadge sentiment={selected.sentiment} />
                <GeoBadge country={selected.country} />
                {selected.rating && (
                  <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-0.5 font-medium text-slate-700">
                    {selected.rating} ★ Rating
                  </span>
                )}
              </div>

              <div>
                <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                  Original Verbatim Feedback
                </p>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 leading-relaxed text-slate-800">
                  {selected.title && (
                    <p className="mb-1.5 text-sm font-semibold text-slate-900">{selected.title}</p>
                  )}
                  <p className="whitespace-pre-wrap text-sm">{selected.text}</p>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-lg border border-slate-200 p-3">
                  <p className="text-[11px] font-medium text-slate-400">Publication Date</p>
                  <p className="mt-0.5 font-semibold text-slate-800">{selected.date}</p>
                </div>
                <div className="rounded-lg border border-slate-200 p-3">
                  <p className="text-[11px] font-medium text-slate-400">Journey Stage</p>
                  <p className="mt-0.5 font-semibold text-slate-800">
                    {JOURNEY_STAGE_LABELS[selected.journey_stage] || selected.journey_stage}
                  </p>
                </div>
                <div className="rounded-lg border border-slate-200 p-3">
                  <p className="text-[11px] font-medium text-slate-400">Feedback Type</p>
                  <p className="mt-0.5 font-semibold capitalize text-slate-800">
                    {selected.feedback_type.replaceAll("_", " ")}
                  </p>
                </div>
                <div className="rounded-lg border border-slate-200 p-3">
                  <p className="text-[11px] font-medium text-slate-400">Segments Mentioned</p>
                  <p className="mt-0.5 font-semibold text-slate-800">
                    {selected.segments.join(", ")}
                  </p>
                </div>
              </div>

              <div>
                <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                  Matched Themes (preliminary rule-based)
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {selected.themes.map((t) => (
                    <span
                      key={t}
                      className="rounded-md border border-brand-200 bg-brand-50 px-2 py-1 text-[11px] font-medium text-brand-800"
                    >
                      {dashboardData.theme_labels[t] || t}
                    </span>
                  ))}
                </div>
              </div>

              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-semibold text-slate-600">Geography Evidence</p>
                <p className="mt-1 text-slate-600">{selected.geography_evidence}</p>
                <p className="mt-2 text-[11px] font-semibold text-slate-600">Collection Detail</p>
                <p className="mt-1 text-slate-500">
                  {selected.source_detail} · {selected.collection_method}
                </p>
              </div>

              {selected.public_url && (
                <a
                  href={selected.public_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex w-full items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-xs font-semibold text-slate-800 hover:bg-slate-50"
                >
                  Open Public Source Link <ExternalLink className="h-3.5 w-3.5" />
                </a>
              )}
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}

export default function ExplorerPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-slate-500">Loading Data Explorer…</div>}>
      <ExplorerContent />
    </Suspense>
  );
}
