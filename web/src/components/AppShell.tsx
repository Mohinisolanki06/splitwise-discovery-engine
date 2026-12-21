"use client";

import React, { createContext, useContext, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  CheckSquare,
  ChevronLeft,
  ChevronRight,
  Compass,
  Database,
  FileText,
  FlaskConical,
  LayoutDashboard,
  LogOut,
  Menu,
  PieChart,
  Search,
  ShieldCheck,
  Sparkles,
  UserCircle2,
  X,
} from "lucide-react";
import type { SessionUser } from "@/lib/types";
import { dashboardData } from "@/lib/data";

interface AuthContextValue {
  user: SessionUser | null;
  loading: boolean;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue>({
  user: null,
  loading: true,
  logout: async () => {},
  refreshUser: async () => {},
});

export function useAuth() {
  return useContext(AuthContext);
}

interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: string;
}

const NAV_GROUPS: Array<{ title: string; items: NavItem[] }> = [
  {
    title: "Discovery",
    items: [
      { label: "Overview", href: "/", icon: LayoutDashboard },
      {
        label: "Data Explorer",
        href: "/explorer",
        icon: Database,
        badge: String(dashboardData.totals.total_records),
      },
    ],
  },
  {
    title: "Analysis",
    items: [
      { label: "Themes & Problems", href: "/themes", icon: BarChart3 },
      { label: "Segments & Bias", href: "/segments", icon: PieChart },
      { label: "Prioritisation", href: "/prioritisation", icon: Compass },
    ],
  },
  {
    title: "Validation",
    items: [
      { label: "AI Quality & Evidence", href: "/quality", icon: CheckSquare, badge: "20" },
      { label: "Live Discovery Tester", href: "/tester", icon: FlaskConical },
    ],
  },
  {
    title: "Output",
    items: [{ label: "Insights & Pipeline", href: "/insights", icon: FileText, badge: "9Q" }],
  },
];

const FLAT_NAV = NAV_GROUPS.flatMap((g) => g.items.map((item) => ({ ...item, group: g.title })));

const PAGE_TITLES: Record<string, { group: string; title: string; subtitle: string }> = {
  "/": {
    group: "Discovery",
    title: "Overview",
    subtitle: "Real public feedback coverage, geography honesty & bias diagnostics",
  },
  "/explorer": {
    group: "Discovery",
    title: "Data Explorer",
    subtitle: "Search, filter, inspect & export all verbatim public feedback records",
  },
  "/themes": {
    group: "Analysis",
    title: "Themes & Problems",
    subtitle: "Unique-record quantification separating paywall noise from settlement issues",
  },
  "/segments": {
    group: "Analysis",
    title: "Segments & Bias",
    subtitle: "Explicit group-type mentions, silent-settlement signals & Reddit context notes",
  },
  "/prioritisation": {
    group: "Analysis",
    title: "Opportunity Prioritisation",
    subtitle: "Weighted scoring matrix under Splitwise Growth PM project constraints",
  },
  "/quality": {
    group: "Validation",
    title: "AI Quality & Evidence",
    subtitle: "20-record golden set, live human overrides, corrections & prompt specs",
  },
  "/tester": {
    group: "Validation",
    title: "Live Discovery Tester",
    subtitle: "Test single reviews or batch-upload public feedback CSVs live",
  },
  "/insights": {
    group: "Output",
    title: "Insights & Pipeline",
    subtitle: "9 discovery questions synthesis, clickable evidence citations & exports",
  },
};

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<SessionUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [cmdOpen, setCmdOpen] = useState(false);
  const [cmdQuery, setCmdQuery] = useState("");

  const isLoginRoute = pathname === "/login";

  const refreshUser = async () => {
    try {
      const res = await fetch("/api/auth/me", { cache: "no-store" });
      if (res.ok) {
        const data = await res.json();
        setUser(data.user);
      } else {
        setUser(null);
      }
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, [pathname]);

  useEffect(() => {
    if (!loading && !user && !isLoginRoute) {
      router.replace("/login");
    }
  }, [loading, user, isLoginRoute, router]);

  useEffect(() => {
    setMobileOpen(false);
    setCmdOpen(false);
  }, [pathname]);

  // Global Ctrl+K / Cmd+K quick-jump palette
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCmdOpen((v) => !v);
      } else if (e.key === "Escape") {
        setCmdOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const cmdMatches = useMemo(() => {
    const q = cmdQuery.trim().toLowerCase();
    const pages = FLAT_NAV.filter(
      (n) => !q || n.label.toLowerCase().includes(q) || n.group.toLowerCase().includes(q)
    );
    const records = q.length >= 2
      ? dashboardData.records
          .filter(
            (r) =>
              r.id.toLowerCase().includes(q) ||
              r.text.toLowerCase().includes(q) ||
              r.primary_theme.toLowerCase().includes(q)
          )
          .slice(0, 6)
      : dashboardData.records
          .filter((r) => ["GP0273", "GP0208", "AS0082", "AS0088", "AS0500"].includes(r.id))
          .slice(0, 5);
    return { pages, records };
  }, [cmdQuery]);

  const logout = async () => {
    await fetch("/api/auth/logout", { method: "POST" });
    setUser(null);
    router.replace("/login");
  };

  if (isLoginRoute) {
    return (
      <AuthContext.Provider value={{ user, loading, logout, refreshUser }}>
        {children}
      </AuthContext.Provider>
    );
  }

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <div className="flex flex-col items-center gap-3">
          <div className="h-9 w-9 animate-spin rounded-full border-2 border-brand-600 border-t-transparent" />
          <p className="text-sm font-medium text-slate-500">Loading Discovery Workspace…</p>
        </div>
      </div>
    );
  }

  const pageMeta = PAGE_TITLES[pathname] ?? {
    group: "Workspace",
    title: "Discovery Engine",
    subtitle: "Splitwise Growth PM",
  };

  const currentIdx = FLAT_NAV.findIndex((n) => n.href === pathname);
  const prevPage = currentIdx > 0 ? FLAT_NAV[currentIdx - 1] : null;
  const nextPage = currentIdx >= 0 && currentIdx < FLAT_NAV.length - 1 ? FLAT_NAV[currentIdx + 1] : null;

  const sidebarContent = (isMobile: boolean) => (
    <div className="flex h-full flex-col bg-white">
      {/* Brand header */}
      <div className="flex h-16 items-center justify-between border-b border-slate-200 px-4">
        <Link href="/" className="flex items-center gap-2.5 overflow-hidden">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm">
            <Sparkles className="h-5 w-5" />
          </div>
          {(!collapsed || isMobile) && (
            <div className="min-w-0">
              <div className="truncate text-sm font-semibold text-slate-900">
                Splitwise Discovery
              </div>
              <div className="truncate text-[11px] font-medium text-slate-500">
                Opportunity Intelligence
              </div>
            </div>
          )}
        </Link>
        {isMobile ? (
          <button
            onClick={() => setMobileOpen(false)}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
            aria-label="Close navigation menu"
          >
            <X className="h-5 w-5" />
          </button>
        ) : (
          <button
            onClick={() => setCollapsed((c) => !c)}
            className="hidden rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 lg:inline-flex"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        )}
      </div>

      {/* Quick jump button in sidebar */}
      <div className="px-3 pt-3">
        <button
          type="button"
          onClick={() => {
            setCmdQuery("");
            setCmdOpen(true);
          }}
          className={`flex w-full items-center rounded-lg border border-slate-200 bg-slate-50 text-xs text-slate-500 transition hover:border-slate-300 hover:bg-slate-100 ${
            collapsed && !isMobile ? "justify-center p-2" : "justify-between px-2.5 py-2"
          }`}
          title="Quick jump (Ctrl+K)"
        >
          <span className="flex items-center gap-2">
            <Search className="h-3.5 w-3.5 shrink-0" />
            {(!collapsed || isMobile) && <span>Quick jump…</span>}
          </span>
          {(!collapsed || isMobile) && (
            <kbd className="rounded border border-slate-200 bg-white px-1.5 py-0.5 font-mono text-[10px] text-slate-400">
              Ctrl+K
            </kbd>
          )}
        </button>
      </div>

      {/* Navigation groups */}
      <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
        {NAV_GROUPS.map((group) => (
          <div key={group.title}>
            {(!collapsed || isMobile) && (
              <p className="mb-2 px-2.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                {group.title}
              </p>
            )}
            <div className="space-y-1">
              {group.items.map((item) => {
                const Icon = item.icon;
                const active =
                  item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    title={collapsed && !isMobile ? item.label : undefined}
                    className={`flex items-center justify-between rounded-lg px-2.5 py-2 text-sm font-medium transition-colors ${
                      active
                        ? "bg-brand-50 text-brand-700 ring-1 ring-inset ring-brand-200"
                        : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                    }`}
                  >
                    <span className="flex min-w-0 items-center gap-2.5">
                      <Icon
                        className={`h-4 w-4 shrink-0 ${
                          active ? "text-brand-600" : "text-slate-400"
                        }`}
                      />
                      {(!collapsed || isMobile) && (
                        <span className="truncate">{item.label}</span>
                      )}
                    </span>
                    {(!collapsed || isMobile) && item.badge && (
                      <span
                        className={`ml-2 rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                          active
                            ? "bg-brand-100 text-brand-800"
                            : "bg-slate-100 text-slate-600"
                        }`}
                      >
                        {item.badge}
                      </span>
                    )}
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* Guardrails badge */}
      {(!collapsed || isMobile) && (
        <div className="mx-3 mb-3 rounded-xl border border-slate-200 bg-slate-50 p-3">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-700">
            <ShieldCheck className="h-3.5 w-3.5 text-brand-600" />
            Guardrails Active
          </div>
          <p className="mt-1 text-[11px] leading-relaxed text-slate-500">
            Public data only · PII redacted · No payments, reminders, or rewards.
          </p>
        </div>
      )}

      {/* User profile + Logout */}
      <div className="border-t border-slate-200 p-3">
        <div className="flex items-center gap-2.5 rounded-lg p-1.5">
          <UserCircle2 className="h-8 w-8 shrink-0 text-slate-400" />
          {(!collapsed || isMobile) && (
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-semibold text-slate-800">{user.name}</p>
              <p className="truncate text-[11px] text-slate-500">{user.email}</p>
            </div>
          )}
        </div>
        <button
          onClick={logout}
          className={`mt-1.5 flex w-full items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-slate-300 hover:bg-slate-50 hover:text-slate-900 ${
            collapsed && !isMobile ? "px-0" : ""
          }`}
          title="Log out"
        >
          <LogOut className="h-3.5 w-3.5" />
          {(!collapsed || isMobile) && <span>Log out</span>}
        </button>
      </div>
    </div>
  );

  return (
    <AuthContext.Provider value={{ user, loading, logout, refreshUser }}>
      <div className="flex min-h-screen bg-slate-50">
        {/* Desktop sidebar */}
        <aside
          className={`sticky top-0 hidden h-screen shrink-0 border-r border-slate-200 transition-all duration-200 lg:block ${
            collapsed ? "w-[72px]" : "w-[260px]"
          }`}
        >
          {sidebarContent(false)}
        </aside>

        {/* Mobile sidebar drawer */}
        {mobileOpen && (
          <div className="fixed inset-0 z-50 flex lg:hidden">
            <div
              className="fixed inset-0 bg-slate-900/40 backdrop-blur-[1px]"
              onClick={() => setMobileOpen(false)}
            />
            <aside className="relative z-10 h-full w-[268px] border-r border-slate-200 shadow-xl">
              {sidebarContent(true)}
            </aside>
          </div>
        )}

        {/* Main workspace */}
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200 bg-white/95 px-4 backdrop-blur-sm lg:px-8">
            <div className="flex min-w-0 items-center gap-3">
              <button
                onClick={() => setMobileOpen(true)}
                className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
                aria-label="Open navigation menu"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div className="min-w-0">
                <div className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
                  <span>{pageMeta.group}</span>
                  <span>/</span>
                  <span className="truncate font-semibold text-slate-600">{pageMeta.title}</span>
                </div>
                <p className="hidden truncate text-xs text-slate-500 sm:block">
                  {pageMeta.subtitle}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  setCmdQuery("");
                  setCmdOpen(true);
                }}
                className="hidden items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100 sm:inline-flex"
              >
                <Search className="h-3.5 w-3.5" />
                Search ID / Page
              </button>
              <span className="rounded-full border border-slate-200 bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-700">
                {user.role}
              </span>
            </div>
          </header>

          <main className="mx-auto w-full max-w-[1440px] flex-1 p-4 lg:p-8">{children}</main>

          {/* Sequential page navigation footer */}
          <footer className="mx-auto flex w-full max-w-[1440px] items-center justify-between border-t border-slate-200 px-4 py-4 text-xs lg:px-8">
            <div>
              {prevPage && (
                <Link
                  href={prevPage.href}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 font-medium text-slate-700 hover:border-brand-400 hover:text-brand-700"
                >
                  <ChevronLeft className="h-3.5 w-3.5" /> {prevPage.label}
                </Link>
              )}
            </div>
            <span className="hidden text-[11px] text-slate-400 sm:inline">
              {dashboardData.totals.total_records} unique verbatim records · Part 1 Discovery Engine
            </span>
            <div>
              {nextPage && (
                <Link
                  href={nextPage.href}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3 py-1.5 font-semibold text-white hover:bg-brand-700"
                >
                  {nextPage.label} <ChevronRight className="h-3.5 w-3.5" />
                </Link>
              )}
            </div>
          </footer>
        </div>
      </div>

      {/* Ctrl+K Command Palette */}
      {cmdOpen && (
        <div className="fixed inset-0 z-50 flex items-start justify-center px-4 pt-20">
          <div
            className="fixed inset-0 bg-slate-900/40 backdrop-blur-[1px]"
            onClick={() => setCmdOpen(false)}
          />
          <div className="relative z-10 w-full max-w-lg overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl">
            <div className="flex items-center gap-2 border-b border-slate-200 px-4 py-3">
              <Search className="h-4 w-4 text-slate-400" />
              <input
                autoFocus
                type="text"
                value={cmdQuery}
                onChange={(e) => setCmdQuery(e.target.value)}
                placeholder="Jump to a page or feedback ID (e.g., GP0273, AS0082, simplify)…"
                className="w-full text-sm outline-none placeholder:text-slate-400"
              />
              <button
                onClick={() => setCmdOpen(false)}
                className="rounded px-1.5 py-0.5 text-[10px] font-medium text-slate-400 ring-1 ring-slate-200 hover:text-slate-700"
              >
                ESC
              </button>
            </div>
            <div className="max-h-80 overflow-y-auto p-2 text-xs">
              {cmdMatches.pages.length > 0 && (
                <div className="mb-2">
                  <p className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                    Pages
                  </p>
                  {cmdMatches.pages.map((p) => {
                    const Icon = p.icon;
                    return (
                      <button
                        key={p.href}
                        onClick={() => {
                          setCmdOpen(false);
                          router.push(p.href);
                        }}
                        className="flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-left text-slate-700 hover:bg-brand-50 hover:text-brand-800"
                      >
                        <span className="flex items-center gap-2.5 font-medium">
                          <Icon className="h-4 w-4 text-slate-400" />
                          {p.label}
                        </span>
                        <span className="text-[11px] text-slate-400">{p.group}</span>
                      </button>
                    );
                  })}
                </div>
              )}
              {cmdMatches.records.length > 0 && (
                <div>
                  <p className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                    Feedback Records
                  </p>
                  {cmdMatches.records.map((r) => (
                    <button
                      key={r.id}
                      onClick={() => {
                        setCmdOpen(false);
                        router.push(`/explorer?id=${r.id}`);
                      }}
                      className="flex w-full items-start gap-2.5 rounded-lg px-2.5 py-2 text-left hover:bg-slate-100"
                    >
                      <span className="shrink-0 rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-brand-700">
                        {r.id}
                      </span>
                      <span className="line-clamp-1 text-slate-600">{r.text}</span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </AuthContext.Provider>
  );
}
