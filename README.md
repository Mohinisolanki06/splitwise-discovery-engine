# Splitwise AI Discovery Engine

**User Feedback Discovery & Opportunity Intelligence Engine** built for the **Splitwise Growth PM Graduation Project**.

> **Strategic Goal:** Increase the percentage of shared expenses **fully settled within 7 days** of being added.
>
> **Hard Constraints Respected:** No automated reminders/nudges to debtors · No monetary incentives, rewards, or gamification · No changes to how payments or UPI work · No moving money, holding payment credentials, or contacting group members on a user's behalf.

---

## Live Architecture (9 Modules)

1. **Public Feedback Collection (`src/collect_*.py`)** — Permitted public APIs/feeds only (no logged-in scraping, no private groups; usernames/avatars stripped at ingestion).
2. **Data Cleaning & Deduplication (`src/clean.py`)** — Exact + near-duplicate (`Jaccard >= 0.72`) removal, spam/empty filtering, language tagging (`en` / `en_hinglish`), regex PII redaction.
3. **Relevance & Geography Classification** — Geography labelled `India` **only** on explicit text evidence (never inferred from storefront or language alone).
4. **AI Problem Extraction (`src/extract_problems.py`)** — Production **Groq LLM (`openai/gpt-oss-120b`)** pipeline using versioned Prompt A (`prompts/problem_extraction.txt`), Pydantic schema validation, verbatim quote fidelity checking, and JSONL checkpointing.
5. **Theme Identification & 9-Question Synthesis (`outputs/discovery_9_questions.md`)** — Unique-record theme counts with explicit denominators (`n=982` all vs `n=155` settlement subset), separating paywall noise from settlement friction.
6. **AI Quality & Golden-Set Validation (`src/evaluate.py`, `evaluation/`)** — 20-record hand-labelled golden set comparing **Rule-Based Baseline** vs **Groq `openai/gpt-oss-120b`**, plus 5 documented real corrections (`evaluation/correction_log.csv`).
7. **Opportunity Prioritisation (`src/generate_opportunity_report.py`)** — Weighted 5-dimension comparison (`Score = 0.20F + 0.20S + 0.25M + 0.20C + 0.15E`) with constraint-compliance flags.
8. **Interactive Next.js Dashboard (`web/`)** — 8-page workspace with collapsible sidebar, `Ctrl+K` quick-jump palette, signed-cookie **Login / Logout** (+ 1-click Reviewer demo), deep-linked evidence drawers (`?id=GP0273`), inline human label override editor, and **Live Discovery Tester** (+ batch CSV upload).
9. **Insights & Evidence Exports (`outputs/`)** — Exportable Markdown, CSV, and JSON bundles for the AI Evidence Log and 10-slide deck.

---

## Dataset Coverage & Data-Quality Catches

| Source | Unique Records Kept | Collection Method | Notes |
|---|---:|---|---|
| **Apple App Store** | **513** | Official public RSS JSON (`in` + `us`) | Strong rating balance: 177×1★, 29×2★, 30×3★, 41×4★, **243×5★** (7 exact dupes removed) |
| **Google Play Store** | **311** | `google-play-scraper` (public reviews) | Skewed negative: 248×1★, 45×2★, 30×3★, 23×4★, 65×5★ |
| **Public Forum (Hacker News)** | **158** | Official public Algolia HN Search API | Long-form threads on settling, `Simplify Debts`, roommates, trips, alternatives |
| **Reddit** | 0 verbatim (9 notes separate) | Public JSON (`403`) / RSS (`429`) | Access restrictions **respected (not bypassed)**; context notes kept separate |
| **YouTube** | Pending API key | Official YouTube Data API v3 | Ready-to-run `src/collect_youtube.py` (`YOUTUBE_API_KEY` optional) |

**Total verbatim corpus:** **982 unique records** (`2012-03-05` to `2026-12-20`) · **954 analytical-ready** (`28` ultra-short reviews flagged) · **107 exact duplicates removed on merge** · **0 near-duplicates remaining (`Jaccard >= 0.72`)**.

### Key Data-Quality Catches
- **Google Play 100/100 Storefront Overlap:** All 100 reviews fetched with `country="us", lang="en"` matched the `country="in", lang="en"` pool verbatim. Deduplicating on merge prevented double-counting and proved why storefront alone cannot be trusted as user geography.
- **Strict Geography Distribution:** `India` (explicit text signal): **29** · `Global/other` (explicit): **56** · `Unknown`: **897** *(even though 724 came from `storefront=in`)*.
- **Complaint Bias Check:** 44.3% of rated app-store reviews are 1★ (heavily driven by free-tier caps & paywalls). `paywall_limits` (**22.8%**) is isolated from settlement themes, and **20 smooth/fast-settlement praise records** are tracked separately as counter-evidence.

---

## Golden-Set Validation (`n=20` Real Records)

Evaluated via `python src/evaluate.py` against [golden_set.csv](evaluation/golden_set.csv) (see [evaluation_results.json](evaluation/evaluation_results.json)):

| System | Schema Valid | Relevance F1 | Theme Exact-Match | Geography Acc | Exact Quote Fidelity |
|---|---:|---:|---:|---:|---:|
| **Rule-Based Keyword Baseline** | 100% | 91.4% | 45.0% (Macro-F1: 45.1%) | **95.0%** | — |
| **Groq `openai/gpt-oss-120b`** | **100%** | **91.9%** | **50.0%** (Macro-F1: 43.6%) | 65.0% | **85.0%** (17/20) |
| **Curated Deep Extractions (`n=30`)** | 100% | — | — | — | **100.0%** (30/30) |

> **Honest Error Discovery:** Groq `openai/gpt-oss-120b` outperformed keywords on relevance & theme, but was **over-cautious on geography** (labelled `"rs"`, `"gpay"`, `"bhai saab"`, and `"$"` as `Unknown`) and slightly paraphrased 3 quotes (`AS0246`, `AS0163`, `GP0060`). These exact findings inform Prompt A v2 before scaling to all 954 records.
>
> *Caveat:* A 20-record golden set surfaces failure modes and validates workflow design; it is **not** statistically sufficient to claim population-level accuracy.

### Real Error Corrections Logged (`evaluation/correction_log.csv`)
1. `GP0047`: `"delay of 10 second"` flagged `coordination` → corrected to `paywall_limits` (countdown timer).
2. `GP0060`: `"end of month apartment"` flagged `coordination` → corrected to `paywall_limits` (4/day cap).
3. `GP0064`: `"1 month ... issues regarding calculation"` flagged `coordination` → corrected to `trust_accuracy`.
4. `AS0088`: flagged `settlement_responsibility` → corrected to `coordination` (expected GPay/PhonePe handoff).
5. `GP0067`: flagged `Unknown` geography → corrected to `India` (colloquial Hinglish `"bhai saab"`).

---

## Opportunity Comparison (`outputs/opportunity_report.csv`)

Formula: `Score = 0.20F + 0.20S + 0.25M + 0.20C + 0.15E` (scale `1–5`; adjustable live on `/prioritisation`).

| Rank | Potential Opportunity | Corpus Hits (`n=982`)* | Verified (`n=30`) | Score / 5 | Constraint Fit | Sample IDs |
|---:|---|---:|---:|---:|---|---|
| 1 | **Trust in balance accuracy & reconciliation** | 25 (2.5%) | 4 (H:3, IN:1) | **4.45** | Compliant | `GP0273`, `AS0082`, `AS0342`, `GP0064` |
| 2 | **Balance clarity & 'your share' label confusion** | 14 (1.4%) | 6 (H:1, IN:1) | **4.00** | Compliant | `AS0246`, `GP0222`, `AS0163`, `AS0350`, `AS0265`, `AS0500` |
| 3 | **Settlement responsibility confusion (H6 / Simplify Debts)** | 18 (1.8%) | 2 (H:1) | **3.65** | Compliant | `GP0208`, `AS0242` |
| 4 | **Payment recording gaps (external / partial / bundled)** | 5 (0.5%) | 5 (M:4) | **3.60** | Compliant | `GP0005`, `GP0224`, `GP0265`, `HN0061`, `AS0322` |
| 5 | **Coordination & social awkwardness (non-automated)** | 97 (9.9%)* | 2 (H:1, IN:1) | **3.30** | Compliant (no auto-nudges) | `AS0088`, `AS0457` |
| 6 | **Expense splitting fairness & entry complexity** | 17 (1.7%) | 3 (H:1, IN:1) | **3.00** | Compliant | `HN0113`, `GP0067`, `AS0309` |
| 7 | **Native UPI / in-app payment integration** | 63 (6.4%) | 1 (IN:1) | **2.65** | **Restricted / Out of Scope** | `AS0075` |

*\*Rule-based baseline hits (45.0% golden-set theme accuracy); `Coordination` is inflated by paywall countdown complaints.*

**Key Unbiased Finding:** Initial hypothesis **H6 (`3.65/5`) did NOT rank #1** on public feedback — **Trust in balance accuracy (`4.45/5`)** and **Balance clarity (`4.00/5`)** currently lead, and **intentional >7-day cycles** (`AS0500`, `AS0058`) must be separated from friction delays in primary interviews.

---

## Running Locally

### 1. Python Pipeline
```bash
pip install -r requirements.txt
cp .env.example .env   # or create .env with GROQ_API_KEY=gsk_... and GROQ_MODEL=openai/gpt-oss-120b

# Optional: refresh public sources
python src/collect_google_play.py
python src/collect_app_store.py
python src/collect_hn.py
python src/consolidate_raw.py

# Clean, extract with Groq, evaluate & regenerate reports
python src/clean.py
python src/extract_problems.py --golden          # test on 20-record golden set
python src/extract_problems.py --all             # full corpus (954 analytical-ready)
python src/evaluate.py
python src/generate_opportunity_report.py
python src/export_dashboard_data.py
python src/export_validated_to_web.py
```

### 2. Next.js Interactive Dashboard (`web/`)
```bash
cd web
cp .env.example .env.local   # add GROQ_API_KEY, GROQ_MODEL=openai/gpt-oss-120b, SESSION_SECRET
npm install
npm run build
npm run start -- -p 3000
```
Open **http://localhost:3000**

**Demo Login Credentials (or use 1-Click Reviewer Access):**
- **Email:** `fellow@discovery.local`
- **Password:** `splitwise2026`
- **Reviewer Mode:** Click **"Continue as Reviewer (1-click Demo)"** on `/login`

---

## Deployment Guide — Vercel (Recommended) vs Streamlit

**Recommended: Deploy `web/` on Vercel (Free Tier)**
1. Go to https://vercel.com/new and import `Mohinisolanki06/splitwise-discovery-engine`.
2. Set **Root Directory** to **`web`**.
3. Add **Environment Variables**:
   - `GROQ_API_KEY` = your Groq API key
   - `GROQ_MODEL` = `openai/gpt-oss-120b`
   - `SESSION_SECRET` = random 32-byte string
4. Click **Deploy** — you'll get a public HTTPS URL reviewers can test immediately.

> **Why Vercel instead of Streamlit?** This dashboard is built in Next.js (App Router + server-side `/api/analyze` + HttpOnly cookie auth + `Ctrl+K` quick-jump palette + deep-linked drawers + batch CSV uploader). Streamlit Community Cloud only hosts Python apps, so deploying there would mean maintaining a separate duplicate `app.py` UI.

---

## Security & Privacy Notes
- Never commit `.env`, `.env.local`, or API keys (all gitignored).
- Raw CSV dumps (`data/raw/*.csv`) are excluded from git; only sanitized/cleaned artifacts and summaries are versioned.
- Usernames, avatars, emails, UPI handles, phone numbers, and 11–18 digit numbers are stripped/redacted at ingestion.
- **Note before public deploy:** Upgrade `next@14.2.28` in `web/package.json` to the latest patched Next.js release.

## Known Limitations
- Public posts over-represent vocal complaints and omit silent fast settlements.
- Only **29 / 982** records contain explicit India markers in text; Reddit/YouTube verbatim additions will strengthen Indian context.
- Public feedback establishes **patterns and hypotheses**, not causal proof — primary user interviews (Part 3) are mandatory before locking in the problem statement and MVP.

## Repository Structure
```text
splitwise-discovery-engine/
├── src/                # Collection, cleaning, Groq extraction, evaluation & reporting
├── prompts/            # Versioned LLM system prompts (H6 excluded from Prompt A)
├── data/
│   ├── raw/            # Summary & log (raw CSVs gitignored)
│   ├── cleaned/        # Deduplicated, PII-redacted dataset + cleaning report
│   └── validated/      # Curated verbatim-verified extractions + Groq outputs
├── evaluation/         # 20-record golden set, evaluation results & 5 corrections
├── outputs/            # 9-question synthesis report & opportunity comparison CSV/JSON
├── docs/               # Data dictionary
└── web/                # Next.js 14 dashboard (App Router, Tailwind, Recharts, Groq API)
```
