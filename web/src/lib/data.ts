import rawData from "@/data/dashboard_data.json";
import type { DashboardData } from "./types";

export const dashboardData = rawData as DashboardData;

export const JOURNEY_STAGE_LABELS: Record<string, string> = {
  expense_logging: "Expense Logging & Splitting",
  balance_understanding: "Balance Understanding",
  balance_verification: "Balance Verification & Trust",
  coordination_followup: "Coordination & Follow-up",
  payment_execution: "Payment Execution",
  payment_recording: "Payment Recording / Settle-up",
  app_access_paywall: "App Access / Paywall",
  general_or_unknown: "General / Unspecified",
};

export const RELEVANCE_LABELS: Record<string, string> = {
  relevant: "Relevant (Settlement)",
  partially_relevant: "Partially Relevant",
  irrelevant: "Irrelevant / Out of Scope",
};

// Colorblind-safe chart palette (Okabe-Ito inspired)
export const CHART_COLORS = {
  teal: "#0D9488",
  blue: "#2563EB",
  sky: "#0284C7",
  amber: "#D97706",
  vermilion: "#C2410C",
  purple: "#7C3AED",
  slate: "#64748B",
  slateLight: "#CBD5E1",
};
