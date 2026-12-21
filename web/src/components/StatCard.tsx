import React from "react";

interface StatCardProps {
  label: string;
  value: string | number;
  subtext?: string;
  icon?: React.ReactNode;
  accent?: "teal" | "blue" | "amber" | "slate";
}

const ACCENT_MAP = {
  teal: "bg-brand-50 text-brand-700 border-brand-200",
  blue: "bg-blue-50 text-blue-700 border-blue-200",
  amber: "bg-amber-50 text-amber-700 border-amber-200",
  slate: "bg-slate-100 text-slate-700 border-slate-200",
};

export function StatCard({
  label,
  value,
  subtext,
  icon,
  accent = "slate",
}: StatCardProps) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-slate-300">
      <div className="flex items-start justify-between gap-2">
        <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
          {label}
        </p>
        {icon && (
          <div
            className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border ${ACCENT_MAP[accent]}`}
          >
            {icon}
          </div>
        )}
      </div>
      <p className="mt-2 text-2xl font-bold tracking-tight text-slate-900">
        {value}
      </p>
      {subtext && (
        <p className="mt-1 text-xs leading-relaxed text-slate-500">{subtext}</p>
      )}
    </div>
  );
}
