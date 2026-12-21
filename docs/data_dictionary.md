# Data Dictionary — Raw Public Feedback Schema

All source collectors write records in this common schema (CSV, UTF-8) before merging into `data/raw/all_raw_feedback.csv`.

| Column | Type | Description |
|---|---|---|
| `feedback_id` | string | Unique record ID (`GP001`, `AS001`, `RD001`, `YT001`, `WEB001`, ...) |
| `source` | string | `Google Play`, `Apple App Store`, `Reddit`, `YouTube`, `Public Blog/Forum` |
| `source_detail` | string | e.g., subreddit name, app store region (`in`, `us`), video title/ID, article title |
| `date` | string | Publication date (`YYYY-MM-DD`) if available, else `unknown` |
| `collection_date` | string | Date collected (`YYYY-MM-DD`) |
| `review_text` | string | Actual public feedback text (no usernames, no invented content) |
| `title` | string | Review/post title if present, else empty |
| `rating` | string | Numeric star rating (1–5) for app stores, else empty |
| `app_version` | string | App version if exposed by store, else empty |
| `country` | string | `India`, `Global/other`, or `Unknown` — **never** inferred solely from language |
| `geography_evidence` | string | Basis for `country` label (e.g., `Play Store storefront: in (not verified user location)`, `Explicit India mention: ₹/INR/UPI/city`, `Subreddit: r/IndiaInvestments`, `none`) |
| `language` | string | Detected/reported language code (e.g., `en`, `hi`, `mixed`, `unknown`) |
| `public_url` | string | Original public URL to the store listing, post, or thread (no private/logged-in URLs) |
| `collection_method` | string | Exact method used (`public_rss_feed`, `google_play_public_reviews`, `public_json_api`, `youtube_data_api_v3`, `manual_public_extract`) |

## Note on Geography (`country` vs `storefront`)
App Store and Play Store country storefronts (`in`) indicate where a review was posted/served, **not** a guaranteed user citizenship or current city. For strict analytical rigor, we record both `country` and `geography_evidence`.
