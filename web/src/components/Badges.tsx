import React from "react";

export function SentimentBadge({ sentiment }: { sentiment: string }) {
  const styles: Record<string, string> = {
    positive: "bg-teal-50 text-teal-800 border-teal-200",
    neutral: "bg-slate-100 text-slate-700 border-slate-200",
    negative: "bg-orange-50 text-orange-800 border-orange-200",
  };
  const label: Record<string, string> = {
    positive: "▲ Positive",
    neutral: "• Neutral",
    negative: "▼ Negative",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium ${
        styles[sentiment] ?? styles.neutral
      }`}
    >
      {label[sentiment] ?? sentiment}
    </span>
  );
}

export function GeoBadge({ country }: { country: string }) {
  const styles: Record<string, string> = {
    India: "bg-blue-50 text-blue-800 border-blue-200",
    "Global/other": "bg-purple-50 text-purple-800 border-purple-200",
    Unknown: "bg-slate-100 text-slate-600 border-slate-200",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium ${
        styles[country] ?? styles.Unknown
      }`}
    >
      {country}
    </span>
  );
}

export function RelevanceBadge({ relevance }: { relevance: string }) {
  const styles: Record<string, string> = {
    relevant: "bg-brand-50 text-brand-800 border-brand-200",
    partially_relevant: "bg-amber-50 text-amber-800 border-amber-200",
    irrelevant: "bg-slate-100 text-slate-500 border-slate-200",
  };
  const labels: Record<string, string> = {
    relevant: "Relevant",
    partially_relevant: "Partial",
    irrelevant: "Irrelevant",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium ${
        styles[relevance] ?? styles.irrelevant
      }`}
    >
      {labels[relevance] ?? relevance}
    </span>
  );
}
