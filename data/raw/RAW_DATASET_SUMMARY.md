# Raw Public Feedback Dataset Summary (2026-12-21)

**Master verbatim file:** `data/raw/all_raw_feedback.csv`  
**Total unique verbatim records:** **982** (duplicates dropped on merge: 107)  
**Date range:** `2012-03-05` to `2026-12-20`

## Breakdown by Source
| Source | Unique Records | Share |
|---|---:|---:|
| Apple App Store | 513 | 52.2% |
| Google Play | 311 | 31.7% |
| Public Forum (Hacker News) | 158 | 16.1% |

## Storefront Context (App Stores Only)
- India storefront (`storefront=in`): **724** reviews *(unverified user location unless text explicitly signals India)*
- US storefront comparison pool (`storefront=us`): **100** reviews

## Breakdown by Verified Text Geography
| Geography Label | Count | Share |
|---|---:|---:|
| Unknown | 897 | 91.3% |
| Global/other | 56 | 5.7% |
| India | 29 | 3.0% |

## App Store Rating Distribution (Bias Check)
| Rating | Count | Share of Rated |
|---|---:|---:|
| 1-star | 365 | 44.3% |
| 2-star | 66 | 8.0% |
| 3-star | 53 | 6.4% |
| 4-star | 59 | 7.2% |
| 5-star | 281 | 34.1% |

## Non-Verbatim Context Notes & Templates (Kept Separate)
- `data/raw/reddit_search_synthesis_notes.csv` — 9 search-index synthesis notes from public Indian/global Reddit threads (direct Reddit JSON returned HTTP 403, RSS returned HTTP 429; respected without bypassing). **Excluded from verbatim counts.**
- `data/raw/reddit_manual_import_template.csv` — Ready for manual logged-out browser imports of specific Reddit threads.
- `data/raw/youtube_manual_import_template.csv` — Ready for manual comment imports (or set `YOUTUBE_API_KEY` in `.env` and run `src/collect_youtube.py`).

## Privacy Check
- Reviewer names, avatars, usernames, author channel IDs, and profile links are stripped at ingestion.
- Regex redaction replaces obvious emails, UPI handles, phone numbers, and 11–18 digit numbers before writing CSVs.
