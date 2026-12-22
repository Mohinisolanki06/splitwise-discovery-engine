"""Prepare real collected raw feedback for the Next.js Discovery Engine dashboard.

Strict honesty rules:
- Uses ONLY real verbatim records from `data/raw/all_raw_feedback.csv`.
- Applies transparent preliminary rule-based classification tagged as
  `classification_source='preliminary_rule_based'` (NOT presented as LLM output).
  Once Groq LLM extraction runs in Phase 3, validated records replace these fields.
- Keeps Reddit search-index notes in a separate array (`reddit_context_notes`)
  so they never inflate verbatim record counts.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from taxonomy import classify_geography_strict

ROOT = Path(__file__).resolve().parent.parent
RAW_MASTER = ROOT / "data" / "raw" / "all_raw_feedback.csv"
CLEAN_MASTER = ROOT / "data" / "cleaned" / "cleaned_feedback.csv"
REDDIT_NOTES = ROOT / "data" / "raw" / "reddit_search_synthesis_notes.csv"
COLLECTION_LOG = ROOT / "data" / "raw" / "collection_log.txt"
OUT_JSON = ROOT / "web" / "src" / "data" / "dashboard_data.json"

# Preliminary rule-based keyword taxonomy (transparent, reproducible, replaceable by Groq LLM).
THEME_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    ("paywall_limits", "Paywall / Free-tier Limits", re.compile(
        r"\b(paywall\w*|subscription|pro\s+(?:version|features?|plan|membership)|annual\s+fee|paid\s+user|"
        r"daily\s+(?:limit|expense\s+cap|cap)|expense\s+cap|cap\s+of\s+\d|[2-5]\s+expenses\s+(?:per|a)\s+day|"
        r"limit\s+(?:of|to)\s+\d|free\s+(?:tier|user|version|trial)|ads?\b|advertis\w*|"
        r"wait(?:ing)?\s+time|10[\s-]*seconds?\s+(?:wait|delay)|(?:wait|delay)\s+(?:of\s+)?10\s*seconds?|"
        r"countdown|refund|premium\s+membership|charged\s+without|cancel(?:led)?\s+(?:my\s+)?(?:trial|sub|membership)|"
        r"charge\s+money|money\s+grab|greedy|expensive|price|1399|999|rs\.?\s*\d{3,4})\b", re.I)),
    ("settlement_responsibility", "Settlement Responsibility", re.compile(
        r"\b(who\s+(?:to|should|do\s+i)\s+pay|who\s+owes\s+wh(?:o|om)|simplify\s+debts?|"
        r"debt\s+simplif\w*|paying\s+someone\s+(?:i\s+didn|else)|middleman|redirect|confus.*who|"
        r"unclear\s+who|owes\s+someone\s+else)\b", re.I)),
    ("balance_clarity", "Balance Clarity", re.compile(
        r"\b(tally|total\s+balance|net\s+balance|doesn'?t\s+add\s+up|hard\s+to\s+(?:understand|follow|track)|"
        r"confus.*balance|calculate\s+in\s+the\s+end|summary|breakdown|overview|running\s+total|"
        r"how\s+much\s+i\s+owe|total\s+spent)\b", re.I)),
    ("trust_accuracy", "Trust & Accuracy", re.compile(
        r"\b(wrong\s+(?:balance|math|amount|calculation)|bug|glitch|error|miscalculat|"
        r"inaccurate|discrepanc|changed\s+without|double\s+(?:count|charge|entry)|duplicate|"
        r"fake\s+settle|clicked\s+settle|didn'?t\s+actually\s+pay|trust|audit|calculation\s+issues?|issues?\s+regarding\s+calculation)\b", re.I)),
    ("payment_recording", "Payment Recording", re.compile(
        r"\b(record\s+(?:a\s+)?(?:cash|payment)|mark\s+(?:as\s+)?paid|partial\s+payment|"
        r"payback|reimburse|undo\s+settle|accidentally\s+settled|logged\s+as\s+expense|"
        r"settle\s+up\s+button|forgot\s+to\s+record|manual.*record|settled?\s+outside)\b", re.I)),
    ("payment_friction", "Payment Friction (UPI / Rail)", re.compile(
        r"\b(upi|gpay|google\s?pay|phone\s?pe|paytm|venmo|zelle|paypal|cash\s?app|"
        r"direct\s+pay|in-?app\s+pay|pay\s+directly|payment\s+integration|bank\s+transfer|"
        r"credit\s+card\s+option|splitwise\s+pay)\b", re.I)),
    ("expense_splitting", "Expense Splitting", re.compile(
        r"\b(split\s+(?:equally|unequally|by\s+share|itemized|receipt)|itemiz|"
        r"percentage|custom\s+split|tax\s+and\s+tip|alcohol|veg|non-?veg|fair\s+split|"
        r"recurring\s+(?:bill|expense)|default\s+split|receipt\s+scan|currency)\b", re.I)),
    # Strict human/group settlement coordination ONLY (no generic 'delay', 'month', 'week', 'wait', 'never').
    ("coordination", "Coordination & Reminders", re.compile(
        r"\b(auto[\s-]*remind\w*|remind\w*\s+(?:a\s+)?(?:friend|friends|roommate|flatmate|someone|people|them|members?|debtor|money)|"
        r"money\s+reminder|awkward\s+to\s+(?:have\s+to\s+)?(?:remind|ask|chase)|"
        r"chase\s+(?:friends?|people|them|payments?|money)|follow\s+up\s+(?:with|on)\s+(?:friends?|payments?|debts?)|"
        r"call\s+them\s+and\s+say|stall\w*|won'?t\s+pay\s+(?:back|me|us)|refus\w*\s+to\s+pay|"
        r"doesn'?t\s+respond|slow\s+to\s+settle|unsettled\s+expenses?|haven'?t\s+settled|"
        r"remember\s+to\s+pay\s+back|avoid\s+paying|still\s+have\s+expenses\s+to\s+add)\b", re.I)),
    ("financial_availability", "Financial Availability", re.compile(
        r"\b(can'?t\s+afford|no\s+money|broke|salary\s+day|paycheck|cash\s+crunch|"
        r"tight\s+budget|wait\s+until\s+paid|short\s+on\s+cash)\b", re.I)),
    ("usability", "Usability & UX", re.compile(
        r"\b(ui\b|ux\b|interface|dark\s+mode|crash|freeze|slow|lag|login|sign\s+in|"
        r"sync|notification|export|csv|widget|cluttered|navigate|hard\s+to\s+use|"
        r"user\s+friendly|easy\s+to\s+use|simple\s+and\s+easy|great\s+app)\b", re.I)),
]

SEGMENT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Flatmates / Roommates", re.compile(r"\b(roommate|flatmate|housemate|apartment|rent|wifi|wi-?fi|utilities|electric|grocer|household|pg\b|hostel)\b", re.I)),
    ("Travel Groups", re.compile(r"\b(trip|vacation|travel|holiday|goa|manali|flight|hotel|airbnb|road\s+trip|group\s+trip|weekend)\b", re.I)),
    ("Couples / Partners", re.compile(r"\b(couple|partner|wife|husband|boyfriend|girlfriend|spouse|fiance|live-?in|dating)\b", re.I)),
    ("Colleagues / Office", re.compile(r"\b(colleague|coworker|co-?worker|office|team\s+lunch|work\s+lunch|farewell)\b", re.I)),
    ("Friends", re.compile(r"\b(friend|friends|buddy|buddies|hangout|dinner\s+with|group\s+of\s+friends|night\s+out)\b", re.I)),
    ("Family", re.compile(r"\b(family|sibling|brother|sister|parents|mom|dad)\b", re.I)),
]

SETTLEMENT_THEMES = {
    "settlement_responsibility",
    "balance_clarity",
    "trust_accuracy",
    "payment_recording",
    "coordination",
    "expense_splitting",
    "financial_availability",
}

POSITIVE_RE = re.compile(r"\b(love|great|best|awesome|amazing|helpful|useful|life\s?saver|easy|smooth|recommend|fantastic|perfect|excellent|good\s+app)\b", re.I)
NEGATIVE_RE = re.compile(r"\b(worst|terrible|useless|waste|hate|scam|fraud|uninstall|garbage|trash|horrible|awful|bad|broken|annoying|frustrat|greedy|rip\s?off)\b", re.I)
FAST_SETTLE_RE = re.compile(r"\b(easy\s+to\s+settle|settled?\s+quick|works?\s+great|seamlessly|saves?\s+so\s+much|keeps?\s+everything\s+organized|no\s+issues?|stress[- ]free|hassle[- ]free)\b", re.I)
FEATURE_REQ_RE = re.compile(r"\b(please\s+add|plz\s+add|would\s+love|should\s+add|wish\s+it\s+had|feature\s+request|need\s+an\s+option|add\s+an?\s+option|suggestion)\b", re.I)


def classify_sentiment(text: str, rating: str) -> str:
    if rating in {"1", "2"}:
        return "negative"
    if rating == "3":
        return "neutral"
    if rating in {"4", "5"}:
        return "positive"
    pos = len(POSITIVE_RE.findall(text))
    neg = len(NEGATIVE_RE.findall(text))
    if neg > pos:
        return "negative"
    if pos > neg:
        return "positive"
    return "neutral"


def classify_feedback_type(text: str) -> str:
    if FEATURE_REQ_RE.search(text):
        return "feature_request"
    if text.strip().endswith("?") and len(text) < 220:
        return "question"
    if re.search(r"\b(i\s+use|we\s+use|my\s+friends|our\s+trip|with\s+my|i\s+paid|i\s+tried|i\s+had|yesterday|last\s+month|for\s+years|switched\s+to|uninstalled|moved\s+to)\b", text, re.I):
        return "personal_experience"
    return "general_opinion"


def extract_themes(combined: str) -> list[str]:
    matched = [key for key, _, pat in THEME_PATTERNS if pat.search(combined)]
    # Exclude paywall/subscription/billing records from coordination so countdown timers
    # or expiry reminders never inflate group-settlement coordination counts.
    if "paywall_limits" in matched and "coordination" in matched:
        matched = [k for k in matched if k != "coordination"]
    return matched if matched else ["other"]


def extract_segments(combined: str) -> list[str]:
    matched = [label for label, pat in SEGMENT_PATTERNS if pat.search(combined)]
    return matched if matched else ["Unknown"]


def extract_journey_stage(themes: list[str], combined: str) -> str:
    primary = themes[0]
    if primary == "expense_splitting":
        return "expense_logging"
    if primary in {"balance_clarity", "settlement_responsibility"}:
        return "balance_understanding"
    if primary == "trust_accuracy":
        return "balance_verification"
    if primary == "coordination":
        return "coordination_followup"
    if primary in {"payment_friction", "financial_availability"}:
        return "payment_execution"
    if primary == "payment_recording":
        return "payment_recording"
    if primary == "paywall_limits":
        return "app_access_paywall"
    if re.search(r"\b(settle|paid|pay)\b", combined, re.I):
        return "payment_execution"
    return "general_or_unknown"


def extract_relevance(themes: list[str], combined: str) -> str:
    if any(t in SETTLEMENT_THEMES for t in themes):
        return "relevant"
    if "payment_friction" in themes or re.search(r"\b(splitwise|settle|bill|split|expense|group|owe)\b", combined, re.I):
        if themes == ["paywall_limits"]:
            return "partially_relevant"
        return "partially_relevant"
    return "irrelevant"


def main() -> None:
    records: list[dict] = []
    source_csv = RAW_MASTER if RAW_MASTER.exists() else CLEAN_MASTER
    with source_csv.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            title = (row.get("title") or "").strip()
            text = (row.get("review_text") if row.get("review_text") is not None else row.get("review_text_clean") or "").strip()
            combined = f"{title} {text}".strip()
            strict_geo, strict_ev = classify_geography_strict(combined)
            themes = extract_themes(combined)
            segments = extract_segments(combined)
            rating = (row.get("rating") or "").strip()
            sentiment = classify_sentiment(combined, rating)
            relevance = extract_relevance(themes, combined)
            fb_type = classify_feedback_type(combined)
            stage = extract_journey_stage(themes, combined)
            storefront = ""
            sd = row.get("source_detail") or ""
            m_sf = re.search(r"storefront=([a-z]{2})", sd)
            if m_sf:
                storefront = m_sf.group(1)

            records.append(
                {
                    "id": row["feedback_id"],
                    "source": row["source"],
                    "source_detail": sd,
                    "storefront": storefront,
                    "date": row["date"],
                    "title": title,
                    "text": text,
                    "rating": int(rating) if rating.isdigit() else None,
                    "app_version": row.get("app_version") or "",
                    "country_v1_ingestion": row.get("country") or "Unknown",
                    "country": strict_geo,
                    "geography_evidence": strict_ev,
                    "public_url": row["public_url"],
                    "collection_method": row["collection_method"],
                    # Preliminary rule-based fields (transparently tagged)
                    "relevance": relevance,
                    "primary_theme": themes[0],
                    "themes": themes,
                    "journey_stage": stage,
                    "segments": segments,
                    "sentiment": sentiment,
                    "feedback_type": fb_type,
                    "mentions_fast_or_smooth": bool(FAST_SETTLE_RE.search(combined)),
                    "classification_source": "preliminary_rule_based",
                }
            )

    reddit_notes: list[dict] = []
    if REDDIT_NOTES.exists():
        with REDDIT_NOTES.open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                reddit_notes.append(
                    {
                        "id": row["feedback_id"],
                        "source_detail": row["source_detail"],
                        "text": row["review_text"],
                        "country": row["country"],
                        "geography_evidence": row["geography_evidence"],
                        "public_url": row["public_url"],
                    }
                )

    log_lines = (
        [ln.strip() for ln in COLLECTION_LOG.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if COLLECTION_LOG.exists()
        else []
    )

    theme_labels = {key: label for key, label, _ in THEME_PATTERNS}
    theme_labels["other"] = "Other / General"

    # Compute unique-record theme counts across ALL records AND across settlement-relevant records.
    all_theme_counts = Counter()
    rel_theme_counts = Counter()
    primary_theme_counts = Counter()
    for r in records:
        primary_theme_counts[r["primary_theme"]] += 1
        for t in set(r["themes"]):
            all_theme_counts[t] += 1
            if r["relevance"] == "relevant":
                rel_theme_counts[t] += 1

    relevant_count = sum(1 for r in records if r["relevance"] == "relevant")
    dates = sorted(r["date"] for r in records if r["date"] and r["date"] != "unknown")

    payload = {
        "generated_at": dt.date.today().isoformat(),
        "classification_mode": "preliminary_rule_based",
        "classification_disclaimer": (
            "Preliminary keyword-based taxonomy on real collected verbatim records. "
            "Not yet processed by Groq LLM or validated against the 20-record human golden set."
        ),
        "totals": {
            "total_records": len(records),
            "relevant": relevant_count,
            "partially_relevant": sum(1 for r in records if r["relevance"] == "partially_relevant"),
            "irrelevant": sum(1 for r in records if r["relevance"] == "irrelevant"),
            "storefront_in": sum(1 for r in records if r["storefront"] == "in"),
            "storefront_us": sum(1 for r in records if r["storefront"] == "us"),
            "geo_india": sum(1 for r in records if r["country"] == "India"),
            "geo_global": sum(1 for r in records if r["country"] == "Global/other"),
            "geo_unknown": sum(1 for r in records if r["country"] == "Unknown"),
            "fast_or_smooth_mentions": sum(1 for r in records if r["mentions_fast_or_smooth"]),
            "date_min": dates[0] if dates else "unknown",
            "date_max": dates[-1] if dates else "unknown",
        },
        "theme_labels": theme_labels,
        "theme_summary": [
            {
                "key": k,
                "label": theme_labels.get(k, k),
                "unique_records": all_theme_counts[k],
                "primary_records": primary_theme_counts[k],
                "relevant_subset_records": rel_theme_counts[k],
                "share_of_all_pct": round(all_theme_counts[k] / len(records) * 100, 1) if records else 0,
                "is_settlement_theme": k in SETTLEMENT_THEMES,
            }
            for k in sorted(all_theme_counts, key=lambda x: all_theme_counts[x], reverse=True)
        ],
        "sources_status": [
            {
                "source": "Apple App Store",
                "status": "collected",
                "count": sum(1 for r in records if r["source"] == "Apple App Store"),
                "method": "Official public RSS JSON feed (in + us)",
                "note": "520 raw fetched; 7 exact dupes removed on consolidation.",
            },
            {
                "source": "Google Play Store",
                "status": "collected",
                "count": sum(1 for r in records if r["source"] == "Google Play"),
                "method": "google-play-scraper (public reviews)",
                "note": "411 fetched; 100/100 US-storefront overlaps with IN pool removed.",
            },
            {
                "source": "Public Forum (Hacker News)",
                "status": "collected",
                "count": sum(1 for r in records if r["source"] == "Public Forum (Hacker News)"),
                "method": "Official Algolia HN Search API",
                "note": "Rich long-form threads on settling, Simplify Debts & alternatives.",
            },
            {
                "source": "Reddit (Indian + Global subs)",
                "status": "restricted",
                "count": 0,
                "method": "Public JSON (403) / RSS (429) — respected",
                "note": f"{len(reddit_notes)} non-verbatim search-index notes stored separately; manual CSV template ready.",
            },
            {
                "source": "YouTube Comments",
                "status": "pending_key",
                "count": 0,
                "method": "Official YouTube Data API v3",
                "note": "Collector ready (src/collect_youtube.py); awaiting YOUTUBE_API_KEY in .env.",
            },
            {
                "source": "Public Blogs / Other Forums",
                "status": "template_ready",
                "count": 0,
                "method": "Manual public extract CSV",
                "note": "Template ready in data/raw/public_blogs_manual_template.csv.",
            },
        ],
        "collection_log": log_lines,
        "reddit_context_notes": reddit_notes,
        "records": records,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    size_kb = OUT_JSON.stat().st_size / 1024
    print(f"Exported {len(records)} real records -> {OUT_JSON} ({size_kb:.1f} KB)")
    print(f"Relevant={relevant_count}, Fast/smooth={payload['totals']['fast_or_smooth_mentions']}")
    print("Top themes (unique records):")
    for t in payload["theme_summary"][:8]:
        print(f"  {t['label']}: {t['unique_records']} ({t['share_of_all_pct']}%)")


if __name__ == "__main__":
    main()
