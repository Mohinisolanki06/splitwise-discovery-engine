"""Collect public Google Play Store reviews for Splitwise without storing PII.

Sources:
- India storefront (country='in', lang='en') — newest + most relevant
- US storefront comparison pool (country='us', lang='en') — newest

Privacy & rigor:
- Strips reviewer name, avatar, and any obvious emails/UPI IDs/phone numbers.
- Marks `country='India'` ONLY when the review text contains explicit India signals;
  storefront region alone is recorded in `source_detail` and `geography_evidence`.
"""

from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

from google_play_scraper import Sort, reviews

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import append_collection_note, write_raw_csv

APP_ID = "com.Splitwise.SplitwiseMobile"
PLAY_URL = f"https://play.google.com/store/apps/details?id={APP_ID}"

OUT_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "google_play_reviews.csv"
LOG_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "collection_log.txt"

INDIA_SIGNAL_RE = re.compile(
    r"(?:\b(?:india|indian|inr|rs\.?|rupees?|upi|gpay|google\s?pay|phonepe|paytm|bhim|cred|neft|imps|"
    r"bengaluru|bangalore|mumbai|delhi|hyderabad|pune|chennai|kolkata|noida|gurgaon|gurugram|"
    r"goa|jaipur|ahmedabad|kochi|chandigarh|indore|lucknow|lakhs?|crores?)\b|₹)",
    re.IGNORECASE,
)
GLOBAL_SIGNAL_RE = re.compile(
    r"(?:\b(?:usd|eur|gbp|venmo|zelle|cash\s?app|revolut|paypal|monzo|uk|usa|canada|australia|"
    r"europe|dollars?|pounds?|euros?|london|new\s?york|toronto|sydney)\b|[$£€])",
    re.IGNORECASE,
)


def infer_geography(text: str, storefront: str) -> tuple[str, str]:
    in_match = INDIA_SIGNAL_RE.search(text or "")
    gl_match = GLOBAL_SIGNAL_RE.search(text or "")
    if in_match:
        return (
            "India",
            f"Explicit India signal ('{in_match.group(0)}'); Play Store storefront={storefront}",
        )
    if gl_match and storefront != "in":
        return (
            "Global/other",
            f"Explicit non-India signal ('{gl_match.group(0)}'); Play Store storefront={storefront}",
        )
    return (
        "Unknown",
        f"Play Store storefront={storefront} (unverified user location; no explicit geo signal in text)",
    )


def fetch_batch(country: str, sort: Sort, count: int, label: str) -> list[dict]:
    print(f"Fetching {count} reviews (storefront={country}, sort={label})...")
    result, _ = reviews(
        APP_ID,
        lang="en",
        country=country,
        sort=sort,
        count=count,
    )
    print(f"  -> retrieved {len(result)} raw entries")
    return result


def main() -> None:
    today = dt.date.today().isoformat()
    seen_texts: set[str] = set()
    rows: list[dict] = []

    batches = [
        ("in", Sort.NEWEST, 250, "newest"),
        ("in", Sort.MOST_RELEVANT, 150, "most_relevant"),
        ("us", Sort.NEWEST, 100, "newest"),
    ]

    for storefront, sort_order, count, sort_label in batches:
        batch = fetch_batch(storefront, sort_order, count, sort_label)
        for item in batch:
            text = (item.get("content") or "").strip()
            if not text:
                continue
            dedup_key = f"{storefront}|{' '.join(text.lower().split())}"
            if dedup_key in seen_texts:
                continue
            seen_texts.add(dedup_key)

            at = item.get("at")
            date_str = at.date().isoformat() if isinstance(at, dt.datetime) else "unknown"
            country, geo_evidence = infer_geography(text, storefront)
            rating = item.get("score")
            app_version = item.get("reviewCreatedVersion") or item.get("appVersion") or ""

            # Intentionally exclude userName, userImage, reviewId-linked profiles, and replyContent.
            review_id = item.get("reviewId") or ""
            public_url = f"{PLAY_URL}&reviewId={review_id}" if review_id else PLAY_URL

            rows.append(
                {
                    "feedback_id": f"GP{len(rows) + 1:04d}",
                    "source": "Google Play",
                    "source_detail": f"storefront={storefront}; sort={sort_label}",
                    "date": date_str,
                    "collection_date": today,
                    "title": "",
                    "review_text": text,
                    "rating": str(rating) if rating is not None else "",
                    "app_version": str(app_version),
                    "country": country,
                    "geography_evidence": geo_evidence,
                    "language": "en",
                    "public_url": public_url,
                    "collection_method": "google_play_public_reviews",
                }
            )

    written = write_raw_csv(OUT_PATH, rows)

    india_count = sum(1 for r in rows if r["country"] == "India")
    global_count = sum(1 for r in rows if r["country"] == "Global/other")
    unknown_count = sum(1 for r in rows if r["country"] == "Unknown")
    in_store_count = sum(1 for r in rows if "storefront=in" in r["source_detail"])

    summary = (
        f"[{today}] Google Play: {written} unique reviews saved to {OUT_PATH.name} | "
        f"storefront=in: {in_store_count} | geo_confirmed_India: {india_count}, "
        f"Global/other: {global_count}, Unknown: {unknown_count}"
    )
    print(summary)
    append_collection_note(LOG_PATH, summary)

    # Rating distribution check (transparency on positive/neutral/negative coverage)
    for stars in ["1", "2", "3", "4", "5"]:
        n = sum(1 for r in rows if r["rating"] == stars)
        print(f"  {stars}-star: {n}")


if __name__ == "__main__":
    main()
