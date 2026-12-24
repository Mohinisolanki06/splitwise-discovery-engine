"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Eye, EyeOff, Lock, ShieldCheck, Sparkles, UserCheck } from "lucide-react";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("fellow@discovery.local");
  const [password, setPassword] = useState("splitwise2026");
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleLogin = async (mode: "credentials" | "guest") => {
    setError("");
    setSubmitting(true);
    try {
      const res = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(
          mode === "guest" ? { mode: "guest" } : { mode: "credentials", email, password }
        ),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || "Sign in failed.");
        return;
      }
      router.replace("/");
      router.refresh();
    } catch {
      setError("Network error while signing in.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Left context panel (desktop) */}
      <div className="hidden w-1/2 flex-col justify-between bg-slate-900 p-12 text-white lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 text-white">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-semibold">Splitwise AI Discovery Engine</p>
            <p className="text-xs text-slate-400">Growth PM Opportunity Intelligence</p>
          </div>
        </div>

        <div className="max-w-md space-y-6">
          <h1 className="text-3xl font-bold leading-tight tracking-tight">
            From raw public feedback to validated 7-day settlement opportunities.
          </h1>
          <p className="text-sm leading-relaxed text-slate-300">
            Explore 982 deduplicated, PII-redacted records from Apple App Store, Google Play,
            and Hacker News — with transparent geography verification, complaint-bias checks,
            opportunity scoring, and a live extraction tester.
          </p>
          <div className="grid grid-cols-2 gap-3 pt-2">
            <div className="rounded-xl border border-slate-700/80 bg-slate-800/60 p-4">
              <p className="text-2xl font-bold text-brand-500">982</p>
              <p className="mt-0.5 text-xs text-slate-300">Unique verbatim records</p>
            </div>
            <div className="rounded-xl border border-slate-700/80 bg-slate-800/60 p-4">
              <p className="text-2xl font-bold text-blue-400">954</p>
              <p className="mt-0.5 text-xs text-slate-300">LLM-analysed (26 India-confirmed)</p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 text-xs text-slate-400">
          <ShieldCheck className="h-4 w-4 text-brand-500" />
          Public permitted sources only · Zero PII stored · No payment or reminder actions
        </div>
      </div>

      {/* Right login card */}
      <div className="flex flex-1 items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
          <div className="mb-6 flex items-center gap-2.5 lg:hidden">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white">
              <Sparkles className="h-5 w-5" />
            </div>
            <span className="text-sm font-semibold text-slate-900">
              Splitwise AI Discovery Engine
            </span>
          </div>

          <h2 className="text-xl font-bold text-slate-900">Sign in to workspace</h2>
          <p className="mt-1 text-sm text-slate-500">
            Access the interactive discovery dashboard or continue straight in as a reviewer.
          </p>

          <form
            className="mt-6 space-y-4"
            onSubmit={(e) => {
              e.preventDefault();
              handleLogin("credentials");
            }}
          >
            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                Email address
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 outline-none transition focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
                placeholder="fellow@discovery.local"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                Password
              </label>
              <div className="relative">
                <input
                  type={showPw ? "text" : "password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 pr-10 text-sm text-slate-900 outline-none transition focus:border-brand-600 focus:ring-2 focus:ring-brand-100"
                  placeholder="Enter password"
                />
                <button
                  type="button"
                  onClick={() => setShowPw((v) => !v)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                  aria-label="Toggle password visibility"
                >
                  {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            {error && (
              <div className="rounded-lg border border-orange-200 bg-orange-50 px-3 py-2 text-xs text-orange-800">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-700 disabled:opacity-60"
            >
              <Lock className="h-4 w-4" />
              {submitting ? "Signing in…" : "Sign in"}
            </button>
          </form>

          <div className="my-5 flex items-center gap-3">
            <div className="h-px flex-1 bg-slate-200" />
            <span className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
              For mentors & reviewers
            </span>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <button
            type="button"
            disabled={submitting}
            onClick={() => handleLogin("guest")}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-800 transition hover:border-brand-600 hover:bg-brand-50 hover:text-brand-800 disabled:opacity-60"
          >
            <UserCheck className="h-4 w-4 text-brand-600" />
            Continue as Reviewer (1-click Demo)
            <ArrowRight className="h-4 w-4" />
          </button>

          <div className="mt-5 rounded-xl bg-slate-50 p-3 text-[11px] leading-relaxed text-slate-500">
            <strong className="text-slate-700">Demo workspace credentials:</strong>{" "}
            <code className="rounded bg-slate-200/70 px-1 py-0.5 text-slate-800">
              fellow@discovery.local
            </code>{" "}
            /{" "}
            <code className="rounded bg-slate-200/70 px-1 py-0.5 text-slate-800">
              splitwise2026
            </code>
            . Session uses a signed HttpOnly cookie and never exposes API keys.
          </div>
        </div>
      </div>
    </div>
  );
}
