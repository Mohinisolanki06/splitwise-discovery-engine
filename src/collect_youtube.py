"""Collect public YouTube video comments using the official YouTube Data API v3.

Setup:
  1. Get a free YouTube Data API v3 key from Google Cloud Console.
  2. Add YOUTUBE_API_KEY=your_key to h:\\Splitwise\\splitwise-discovery-engine\\.env
  3. Run: python src/collect_youtube.py

Compliance & privacy:
- Uses ONLY the official YouTube Data API v3 (public comments only).
- Strips authorDisplayName, authorChannelId, and authorProfileImageUrl.
- Redacts emails/phone numbers/UPI IDs before saving CSV.
- Never invents geography; marks `country='India'` only on explicit India text signals.
"""

from __future__ import annotations

import datetime as dt
import os
import re
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import append_collection_note, write_raw_csv

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
OUT_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "youtube_comments.csv"
LOG_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "collection_log.txt"

SEARCH_QUERIES = [
    "splitwise india flatmates",
    "splitwise settle up problem",
    "splitwise simplify debts explained",
    "splitwise alternative india upi",
    "how to split trip expenses friends india",
]

INDIA_SIGNAL_RE = re.compile(
    r"(?:\b(?:india|indian|inr|rs\.?|rupees?|upi|gpay|google\s?pay|phonepe|paytm|bhim|"
    r"bengaluru|bangalore|mumbai|delhi|hyderabad|pune|chennai|kolkata|noida|gurgaon|goa|bhai|paisa)\b|₹)",
    re.IGNORECASE,
)


def infer_geo(text: str, video_title: str) -> tuple[str, str]:
    m = INDIA_SIGNAL_RE.search(f"{text} {video_title}")
    if m:
        return "India", f"Explicit India signal ('{m.group(0)}')"
    return "Unknown", "No explicit geo signal in public YouTube comment or video title"


def search_videos(api_key: str, query: str, max_results: int = 5) -> list[dict]:
    resp = requests.get(
        "https://www.googleapis.com/youtube/v3/search",
        params={
            "part": "snippet",
            "type": "video",
            "q": query,
            "maxResults": max_results,
            "relevanceLanguage": "en",
            "key": api_key,
        },
        timeout=20,
    )
    resp.raise_for_status()
    return [
        {
            "video_id": item["id"]["videoId"],
            "title": item["snippet"]["title"],
        }
        for item in resp.json().get("items", [])
        if item.get("id", {}).get("videoId")
    ]


def fetch_comments(api_key: str, video_id: str, max_results: int = 50) -> list[dict]:
    resp = requests.get(
        "https://www.googleapis.com/youtube/v3/commentThreads",
        params={
            "part": "snippet",
            "videoId": video_id,
            "maxResults": max_results,
            "textFormat": "plainText",
            "order": "relevance",
            "key": api_key,
        },
        timeout=20,
    )
    if resp.status_code == 403:
        # Comments disabled on this video
        return []
    resp.raise_for_status()
    items = resp.json().get("items", [])
    results = []
    for item in items:
        s = item["snippet"]["topLevelComment"]["snippet"]
        # Deliberately omit authorDisplayName, authorChannelUrl, authorChannelId
        results.append(
            {
                "text": (s.get("textDisplay") or "").strip(),
                "date": (s.get("publishedAt") or "")[:10] or "unknown",
            }
        )
    return results


def main() -> None:
    load_dotenv(ENV_PATH)
    api_key = os.getenv("YOUTUBE_API_KEY", "").strip()
    today = dt.date.today().isoformat()

    if not api_key:
        msg = (
            f"[{today}] YouTube: SKIPPED (YOUTUBE_API_KEY not set in .env). "
            "Collector src/collect_youtube.py and manual template youtube_manual_import_template.csv are ready."
        )
        print(msg)
        append_collection_note(LOG_PATH, msg)
        return

    seen_videos: set[str] = set()
    seen_texts: set[str] = set()
    rows: list[dict] = []

    for q in SEARCH_QUERIES:
        print(f"Searching YouTube videos for: {q}")
        videos = search_videos(api_key, q, max_results=5)
        time.sleep(0.3)
        for v in videos:
            vid = v["video_id"]
            if vid in seen_videos:
                continue
            seen_videos.add(vid)
            comments = fetch_comments(api_key, vid, max_results=40)
            time.sleep(0.3)
            print(f"  -> {vid} ({v['title'][:55]}): {len(comments)} comments")
            for cm in comments:
                text = cm["text"]
                if len(text) < 20:
                    continue
                dk = " ".join(text.lower().split())[:200]
                if dk in seen_texts:
                    continue
                seen_texts.add(dk)
                geo, geo_ev = infer_geo(text, v["title"])
                rows.append(
                    {
                        "feedback_id": f"YT{len(rows) + 1:04d}",
                        "source": "YouTube",
                        "source_detail": f"video_id={vid} | {v['title'][:80]}",
                        "date": cm["date"],
                        "collection_date": today,
                        "title": "",
                        "review_text": text,
                        "rating": "",
                        "app_version": "",
                        "country": geo,
                        "geography_evidence": geo_ev,
                        "language": "en",
                        "public_url": f"https://www.youtube.com/watch?v={vid}",
                        "collection_method": "youtube_data_api_v3",
                    }
                )

    written = write_raw_csv(OUT_PATH, rows)
    india_n = sum(1 for r in rows if r["country"] == "India")
    msg = (
        f"[{today}] YouTube: {written} unique comments from {len(seen_videos)} videos "
        f"saved to {OUT_PATH.name} | India: {india_n}, Unknown: {written - india_n}"
    )
    print(msg)
    append_collection_note(LOG_PATH, msg)


if __name__ == "__main__":
    main()
