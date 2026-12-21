"""Collect public Reddit posts & top comments about Splitwise and shared expenses.

Compliance & privacy:
- Uses only public, unauthenticated Reddit JSON/RSS search endpoints (no login, no private subs).
- Respects rate limits with explicit sleep between requests.
- Strips author usernames, avatars, and profile links completely.
- Does NOT bypass 403/429 blocks; logs HTTP status honestly if restricted.
- Geography: marks `country='India'` when from an explicit India subreddit or containing
  explicit India markers in text; marks `Unknown` otherwise.
"""

from __future__ import annotations

import datetime as dt
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote_plus

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import append_collection_note, write_raw_csv

OUT_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "reddit_discussions.csv"
LOG_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "collection_log.txt"

HEADERS = {
    "User-Agent": "windows:splitwise-pm-discovery:v1.0 (academic research; no auth; rate-limited)"
}

INDIA_SUBS = [
    "personalfinanceindia",
    "IndiaInvestments",
    "india",
    "bangalore",
    "mumbai",
    "delhi",
    "hyderabad",
    "pune",
    "gurgaon",
    "Chennai",
    "Kochi",
    "AskIndia",
    "IndiaTech",
    "developersIndia",
]

GLOBAL_SUBS = ["splitwise"]

INDIA_SIGNAL_RE = re.compile(
    r"(?:\b(?:india|indian|inr|rs\.?|rupees?|upi|gpay|google\s?pay|phonepe|paytm|bhim|cred|blinkit|zepto|swiggy|zomato|"
    r"bengaluru|bangalore|mumbai|delhi|hyderabad|pune|chennai|kolkata|noida|gurgaon|gurugram|"
    r"goa|jaipur|ahmedabad|kochi|chandigarh|indore|lucknow|lakhs?|crores?|bhai|paisa)\b|₹)",
    re.IGNORECASE,
)

# Keywords to filter relevant posts/comments
RELEVANCE_RE = re.compile(
    r"(splitwise|splitkaro|split\s+(?:bill|expense|rent)|settle\s*up|owes?\s+(?:me|money)|"
    r"who\s+owes|simplify\s+debt|flatmate.*(?:bill|rent|expense|pay)|roommate.*(?:bill|rent|expense|pay)|"
    r"trip.*(?:expense|split|settle))",
    re.IGNORECASE,
)


def fetch_json(url: str) -> dict | list | None:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        if resp.status_code != 200:
            print(f"  [HTTP {resp.status_code}] {url}")
            return None
        return resp.json()
    except Exception as exc:
        print(f"  [err] {url}: {exc}")
        return None


def fetch_rss_posts(subreddit: str, query: str) -> list[dict]:
    """Fallback to Reddit's public Atom RSS feed if JSON endpoint is restricted."""
    url = f"https://www.reddit.com/r/{subreddit}/search.rss?q={quote_plus(query)}&restrict_sr=1&sort=relevance&limit=25"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        if resp.status_code != 200:
            print(f"  [RSS HTTP {resp.status_code}] r/{subreddit}")
            return []
        root = ET.fromstring(resp.content)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        posts = []
        for entry in root.findall("atom:entry", ns):
            title = (entry.findtext("atom:title", default="", namespaces=ns) or "").strip()
            link_el = entry.find("atom:link", ns)
            link = link_el.attrib.get("href", "") if link_el is not None else ""
            updated = (entry.findtext("atom:updated", default="", namespaces=ns) or "")[:10]
            content_raw = entry.findtext("atom:content", default="", namespaces=ns) or ""
            # Strip HTML tags crudely
            text = re.sub(r"<[^>]+>", " ", content_raw)
            text = re.sub(r"submitted by\s+/u/\S+", "", text, flags=re.IGNORECASE)
            text = re.sub(r"\[link\]|\[comments\]", "", text, flags=re.IGNORECASE)
            text = " ".join(text.split())
            posts.append(
                {
                    "subreddit": subreddit,
                    "title": title,
                    "text": text,
                    "date": updated or "unknown",
                    "url": link,
                    "permalink": "",
                    "method": "public_rss_feed",
                }
            )
        return posts
    except Exception as exc:
        print(f"  [RSS err] r/{subreddit}: {exc}")
        return []


def collect_subreddit_json(subreddit: str, query: str, limit: int = 20) -> list[dict]:
    url = (
        f"https://www.reddit.com/r/{subreddit}/search.json"
        f"?q={quote_plus(query)}&restrict_sr=1&sort=relevance&t=all&limit={limit}"
    )
    data = fetch_json(url)
    if not data or not isinstance(data, dict):
        return []
    children = data.get("data", {}).get("children", [])
    posts = []
    for ch in children:
        d = ch.get("data", {})
        created = d.get("created_utc")
        date_str = (
            dt.datetime.fromtimestamp(created, tz=dt.timezone.utc).date().isoformat()
            if created
            else "unknown"
        )
        permalink = d.get("permalink") or ""
        posts.append(
            {
                "subreddit": d.get("subreddit") or subreddit,
                "title": (d.get("title") or "").strip(),
                "text": (d.get("selftext") or "").strip(),
                "date": date_str,
                "url": f"https://www.reddit.com{permalink}" if permalink else "",
                "permalink": permalink,
                "num_comments": d.get("num_comments", 0),
                "score": d.get("score", 0),
                "method": "public_json_api",
            }
        )
    return posts


def collect_comments_json(permalink: str, max_comments: int = 6) -> list[dict]:
    if not permalink:
        return []
    url = f"https://www.reddit.com{permalink}.json?limit=25&sort=top"
    data = fetch_json(url)
    if not isinstance(data, list) or len(data) < 2:
        return []
    children = data[1].get("data", {}).get("children", [])
    comments = []
    for ch in children:
        if ch.get("kind") != "t1":
            continue
        d = ch.get("data", {})
        body = (d.get("body") or "").strip()
        if not body or body in {"[deleted]", "[removed]"} or len(body) < 30:
            continue
        created = d.get("created_utc")
        date_str = (
            dt.datetime.fromtimestamp(created, tz=dt.timezone.utc).date().isoformat()
            if created
            else "unknown"
        )
        comments.append(
            {
                "text": body,
                "date": date_str,
                "url": f"https://www.reddit.com{permalink}",
                "score": d.get("score", 0),
            }
        )
        if len(comments) >= max_comments:
            break
    return comments


def geo_label(subreddit: str, text: str) -> tuple[str, str]:
    sub_lower = subreddit.lower()
    in_match = INDIA_SIGNAL_RE.search(text or "")
    if sub_lower in {s.lower() for s in INDIA_SUBS}:
        ev = f"India-focused subreddit r/{subreddit}"
        if in_match:
            ev += f" + text signal ('{in_match.group(0)}')"
        return "India", ev
    if in_match:
        return "India", f"Explicit India signal ('{in_match.group(0)}') in r/{subreddit}"
    return "Unknown", f"Global subreddit r/{subreddit} (no explicit geo signal)"


def main() -> None:
    today = dt.date.today().isoformat()
    seen_texts: set[str] = set()
    rows: list[dict] = []
    json_blocked = False

    # Probe one JSON request first to respect access rules cleanly.
    print("Probing public Reddit JSON endpoint on r/personalfinanceindia...")
    probe = collect_subreddit_json("personalfinanceindia", "splitwise", limit=15)
    if not probe:
        json_blocked = True
        print("Public JSON unavailable/blocked; trying public RSS feeds (no bypassing).")

    # India subreddits
    for sub in INDIA_SUBS:
        queries = ["splitwise"]
        if sub in {"personalfinanceindia", "IndiaInvestments", "bangalore", "mumbai", "delhi"}:
            queries.append("flatmate settle bill")
        for q in queries:
            print(f"Fetching r/{sub} (q='{q}')...")
            posts = (
                fetch_rss_posts(sub, q)
                if json_blocked
                else collect_subreddit_json(sub, q, limit=15)
            )
            time.sleep(1.5)
            print(f"  -> {len(posts)} posts")
            for p in posts:
                combined = f"{p['title']} {p['text']}".strip()
                if not RELEVANCE_RE.search(combined):
                    continue
                if len(combined) < 25:
                    continue
                dedup = " ".join(combined.lower().split())[:200]
                if dedup not in seen_texts:
                    seen_texts.add(dedup)
                    c_label, c_ev = geo_label(p["subreddit"], combined)
                    rows.append(
                        {
                            "feedback_id": f"RD{len(rows) + 1:04d}",
                            "source": "Reddit",
                            "source_detail": f"r/{p['subreddit']} | type=post",
                            "date": p["date"],
                            "collection_date": today,
                            "title": p["title"],
                            "review_text": p["text"] if p["text"] else p["title"],
                            "rating": "",
                            "app_version": "",
                            "country": c_label,
                            "geography_evidence": c_ev,
                            "language": "en",
                            "public_url": p["url"],
                            "collection_method": p["method"],
                        }
                    )
                # Pull top comments for highest-engagement posts when JSON is open
                if not json_blocked and p.get("num_comments", 0) >= 5 and len(rows) < 350:
                    comments = collect_comments_json(p.get("permalink", ""), max_comments=4)
                    time.sleep(1.2)
                    for cm in comments:
                        cdedup = " ".join(cm["text"].lower().split())[:200]
                        if cdedup in seen_texts:
                            continue
                        seen_texts.add(cdedup)
                        c_label, c_ev = geo_label(p["subreddit"], cm["text"])
                        rows.append(
                            {
                                "feedback_id": f"RD{len(rows) + 1:04d}",
                                "source": "Reddit",
                                "source_detail": f"r/{p['subreddit']} | type=comment",
                                "date": cm["date"],
                                "collection_date": today,
                                "title": f"Re: {p['title'][:80]}",
                                "review_text": cm["text"],
                                "rating": "",
                                "app_version": "",
                                "country": c_label,
                                "geography_evidence": c_ev,
                                "language": "en",
                                "public_url": cm["url"],
                                "collection_method": "public_json_api",
                            }
                        )

    # Global comparison pool: r/splitwise
    for sub in GLOBAL_SUBS:
        for q in ["settle", "confused OR simplify OR who owes"]:
            print(f"Fetching r/{sub} (q='{q}')...")
            posts = (
                fetch_rss_posts(sub, q)
                if json_blocked
                else collect_subreddit_json(sub, q, limit=15)
            )
            time.sleep(1.5)
            print(f"  -> {len(posts)} posts")
            for p in posts:
                combined = f"{p['title']} {p['text']}".strip()
                if len(combined) < 25:
                    continue
                dedup = " ".join(combined.lower().split())[:200]
                if dedup in seen_texts:
                    continue
                seen_texts.add(dedup)
                c_label, c_ev = geo_label(p["subreddit"], combined)
                rows.append(
                    {
                        "feedback_id": f"RD{len(rows) + 1:04d}",
                        "source": "Reddit",
                        "source_detail": f"r/{p['subreddit']} | type=post",
                        "date": p["date"],
                        "collection_date": today,
                        "title": p["title"],
                        "review_text": p["text"] if p["text"] else p["title"],
                        "rating": "",
                        "app_version": "",
                        "country": c_label,
                        "geography_evidence": c_ev,
                        "language": "en",
                        "public_url": p["url"],
                        "collection_method": p["method"],
                    }
                )

    written = write_raw_csv(OUT_PATH, rows)
    india_count = sum(1 for r in rows if r["country"] == "India")
    unknown_count = sum(1 for r in rows if r["country"] == "Unknown")
    summary = (
        f"[{today}] Reddit: {written} unique records saved to {OUT_PATH.name} | "
        f"India: {india_count}, Unknown: {unknown_count} | mode={'rss' if json_blocked else 'json'}"
    )
    print(summary)
    append_collection_note(LOG_PATH, summary)


if __name__ == "__main__":
    main()
