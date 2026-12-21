"use client";

import React, { useMemo } from "react";
import Link from "next/link";
import { AlertCircle, ArrowUpRight, EyeOff, MessageSquareQuote, Smile } from "lucide-react";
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

export default function SegmentsPage() {
  const { records, reddit_context_notes, totals } = dashboardData;

  const segmentCounts = useMemo(() => {
    const map: Record<string, number> = {};
    records.forEach((r) => {
      r.segments.forEach((s) => {
        map[s] = (map[s] || 0) + 1;
      });
    });
    return Object.entries(map)
      .map(([segment, count]) => ({
        segment,
        count,
        pct: Number(((count / totals.total_records) * 100).toFixed(1)),
      }))
      .sort((a, b) => b.count - a.count);
  }, [records, totals]);

  const smoothQuotes = useMemo(
    () => records.filter((r) => r.mentions_fast_or_smooth).slice(0, 6),
    [records]
  );

  const negSettlementQuotes = useMemo(
    () =>
      records
        .filter((r) => r.relevance === "relevant" && r.sentiment === "negative")
        .slice(0, 4),
    [records]
  );

  return (
    <div className="space-y-6">
      {/* Segment breakdown */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900">
            Group Segment Mentions (Explicit Evidence Only)
          </h2>
          <p className="mb-4 text-xs text-slate-500">
            Segments are NEVER guessed. Most app-store reviews omit group context and remain Unknown.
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
                    `${v} records (${props.payload.pct}%)`,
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
              How This Engine Accounts for Bias & Silent Settlements
            </h2>
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Expenses that settle smoothly within 7 days leave almost no public trace.
          </p>

          <div className="mt-4 space-y-3 text-xs leading-relaxed text-slate-700">
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
              <strong className="text-amber-900">1. Complaint / Negativity Bias:</strong> 44.3% of
              rated app-store reviews are 1★, heavily driven by free-tier expense caps & annual
              pricing — NOT settlement delays. We isolate <code className="rounded bg-amber-100 px-1">paywall_limits</code>{" "}
              separately so loud pricing anger doesn&apos;t drown out true settlement friction.
            </div>
            <div className="rounded-lg border border-teal-200 bg-teal-50 p-3">
              <strong className="text-teal-900">2. Counter-Evidence Tracking:</strong>{" "}
              {totals.fast_or_smooth_mentions} verbatim records explicitly describe smooth/easy
              tracking or settling, giving a qualitative contrast pool for primary interviews.
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <strong className="text-slate-800">3. Unobserved Population Warning:</strong> Public
              reviews never reveal true 7-day settlement rates, Indian share of silent users, or
              offline WhatsApp/UPI conversations. Part 3 primary interviews must sample{" "}
              <em>both</em> fast and slow settlers.
            </div>
          </div>
        </div>
      </section>

      {/* Side-by-side quote contrast */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center gap-2">
            <Smile className="h-4 w-4 text-teal-600" />
            <h3 className="text-sm font-semibold text-slate-900">
              Smooth / Positive Signals ({totals.fast_or_smooth_mentions} total)
            </h3>
          </div>
          <div className="space-y-3">
            {smoothQuotes.map((q) => (
              <div key={q.id} className="rounded-lg border border-teal-100 bg-teal-50/50 p-3 text-xs">
                <div className="mb-1 flex items-center justify-between text-[11px] text-teal-800">
                  <span className="font-mono font-semibold">{q.id} · {q.source}</span>
                  <span>{q.rating ? `${q.rating} ★` : q.date}</span>
                </div>
                <p className="line-clamp-3 text-slate-700">{q.text}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center gap-2">
            <AlertCircle className="h-4 w-4 text-orange-600" />
            <h3 className="text-sm font-semibold text-slate-900">
              Settlement-Relevant Negative Friction (sample)
            </h3>
          </div>
          <div className="space-y-3">
            {negSettlementQuotes.map((q) => (
              <div key={q.id} className="rounded-lg border border-orange-100 bg-orange-50/50 p-3 text-xs">
                <div className="mb-1 flex items-center justify-between text-[11px] text-orange-800">
                  <span className="font-mono font-semibold">{q.id} · {q.source}</span>
                  <span>{dashboardData.theme_labels[q.primary_theme] || q.primary_theme}</span>
                </div>
                <p className="line-clamp-3 text-slate-700">{q.text}</p>
              </div>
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
                Direct Reddit JSON (403) / RSS (429) were respected without bypassing. Use these
                indexed Indian/global themes solely as hypotheses for primary interviews.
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
