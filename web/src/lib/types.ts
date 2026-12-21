export interface FeedbackRecord {
  id: string;
  source: string;
  source_detail: string;
  storefront: string;
  date: string;
  title: string;
  text: string;
  rating: number | null;
  app_version: string;
  country: "India" | "Global/other" | "Unknown" | string;
  geography_evidence: string;
  public_url: string;
  collection_method: string;
  relevance: "relevant" | "partially_relevant" | "irrelevant" | string;
  primary_theme: string;
  themes: string[];
  journey_stage: string;
  segments: string[];
  sentiment: "positive" | "neutral" | "negative" | string;
  feedback_type: string;
  mentions_fast_or_smooth: boolean;
  classification_source: string;
}

export interface ThemeSummaryItem {
  key: string;
  label: string;
  unique_records: number;
  primary_records: number;
  relevant_subset_records: number;
  share_of_all_pct: number;
  is_settlement_theme: boolean;
}

export interface SourceStatusItem {
  source: string;
  status: "collected" | "restricted" | "pending_key" | "template_ready" | string;
  count: number;
  method: string;
  note: string;
}

export interface RedditContextNote {
  id: string;
  source_detail: string;
  text: string;
  country: string;
  geography_evidence: string;
  public_url: string;
}

export interface DashboardData {
  generated_at: string;
  classification_mode: string;
  classification_disclaimer: string;
  totals: {
    total_records: number;
    relevant: number;
    partially_relevant: number;
    irrelevant: number;
    storefront_in: number;
    storefront_us: number;
    geo_india: number;
    geo_global: number;
    geo_unknown: number;
    fast_or_smooth_mentions: number;
    date_min: string;
    date_max: string;
  };
  theme_labels: Record<string, string>;
  theme_summary: ThemeSummaryItem[];
  sources_status: SourceStatusItem[];
  collection_log: string[];
  reddit_context_notes: RedditContextNote[];
  records: FeedbackRecord[];
}

export interface SessionUser {
  email: string;
  name: string;
  role: "PM Fellow" | "Reviewer";
}
