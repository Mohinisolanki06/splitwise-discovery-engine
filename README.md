# Splitwise AI Discovery Engine

**User Feedback Discovery & Opportunity Intelligence Engine** built for the **Splitwise Growth PM Graduation Project**.

- **Live Dashboard (Vercel):** https://splitwise-discovery-engine-sjrd.vercel.app/ *(Demo: `fellow@discovery.local` / `splitwise2026`, or 1-click Reviewer access)*
- **Full-Corpus AI Extraction:** **`n=954 / 954` (`100.0%`) analytical-ready records analysed by Groq LLM (`Prompt v2.0`)** — verbatim exact quote fidelity **`933/954` (`97.8%`)**, 30-record random spot-check **`29/30` (`96.7%`)** ([llm_spot_check_30.md](evaluation/llm_spot_check_30.md)). Models stamped per row: `qwen/qwen3.8-27b` (`590`), `openai/gpt-oss-120b` (`360`), `openai/gpt-oss-20b` (`4`). *(28 ultra-short records remain `low_info_rule_only`.)*

> **Strategic Goal:** Increase the percentage of shared expenses **fully settled within 7 days** of being added.
>
> **Hard Constraints Respected:** No automated reminders/nudges to debtors · No monetary incentives, rewards, or gamification · No changes to how payments or UPI work · No moving money, holding payment credentials, or contacting group members on a user's behalf.

---

## Live Architecture (9 Modules)

1. **Public Feedback Collection (`src/collect_*.py`)** — Permitted public APIs/feeds only (no logged-in scraping, no private groups; usernames/avatars stripped at ingestion).
2. **Data Cleaning & Deduplication (`src/clean.py`)** — Exact + near-duplicate (`Jaccard >= 0.72`) removal, spam/empty filtering, language tagging (`en` / `en_hinglish`), regex PII redaction.
3. **Relevance & Geography Classification** — Geography labelled `India` **only** on explicit text evidence (never inferred from storefront or language alone).
4. **AI Problem Extraction (`src/extract_problems.py`)** — Production **Groq LLM (`openai/gpt-oss-120b`)** pipeline using versioned Prompt A (`prompts/problem_extraction.txt`), Pydantic schema validation, verbatim quote fidelity checking, and JSONL checkpointing.
5. **Theme Identification & 9-Question Synthesis (`outputs/discovery_9_questions.md`)** — Unique-record theme counts with explicit denominators (`n=982` all vs `n=81` cleaned settlement subset), separating paywall noise from settlement friction.
6. **AI Quality & Golden-Set Validation (`src/evaluate.py`, `evaluation/`)** — 20-record hand-labelled golden set comparing **Rule-Based Baseline** vs **Groq `openai/gpt-oss-120b`**, plus 5 documented real corrections (`evaluation/correction_log.csv`).
7. **Opportunity Prioritisation (`src/generate_opportunity_report.py`)** — Weighted 5-dimension comparison (`Score = 0.20F + 0.20S + 0.25M + 0.20C + 0.15E`) with constraint-compliance flags.
8. **Interactive Next.js Dashboard (`web/`)** — 8-page workspace with collapsible sidebar, `Ctrl+K` quick-jump palette, signed-cookie **Login / Logout** (+ 1-click Reviewer demo), deep-linked evidence drawers (`?id=GP0273`), inline human label override editor, and **Live Discovery Tester** (+ batch CSV upload).
9. **Insights & Evidence Exports (`outputs/`)** — Exportable Markdown, CSV, and JSON bundles for the AI Evidence Log and 10-slide deck.

---

## Dataset Coverage & Data-Quality Catches

| Source | Unique Records Kept | Collection Method | Notes |
|---|---:|---|---|
| **Apple App Store** | **513** | Official public RSS JSON (`in` + `us`) | Strong rating balance: **176×1★, 29×2★, 30×3★, 41×4★, 237×5★** (sum = `513`; 7 exact dupes removed from `520` raw) |
| **Google Play Store** | **311** | `google-play-scraper` (public reviews) | Skewed negative: **189×1★, 37×2★, 23×3★, 18×4★, 44×5★** (sum = `311`; 100/100 US/IN overlaps removed from `411` raw) |
| **Public Forum (Hacker News)** | **158** | Official public Algolia HN Search API | Long-form threads on settling, `Simplify Debts`, roommates, trips, alternatives |
| **Reddit** | 0 verbatim (9 notes separate) | Public JSON (`403`) / RSS (`429`) | Access restrictions **respected (not bypassed)**; context notes kept separate |
| **YouTube** | Pending API key | Official YouTube Data API v3 | Ready-to-run `src/collect_youtube.py` (`YOUTUBE_API_KEY` optional) |

**Total verbatim corpus:** **982 unique records** (`2012-03-05` to `2026-12-20`) · **954 analytical-ready** (`28` ultra-short reviews flagged) · **107 exact duplicates removed on merge** · **0 near-duplicates remaining (`Jaccard >= 0.72`)**.

### Key Data-Quality Catches
- **Google Play 100/100 Storefront Overlap:** All 100 reviews fetched with `country="us", lang="en"` matched the `country="in", lang="en"` pool verbatim. Deduplicating on merge prevented double-counting and proved why storefront alone cannot be trusted as user geography.
- **Strict 3-Cohort Geography Separation (`v2.0-strict`, 0 records discarded — see [geography_stratified_report.md](outputs/geography_stratified_report.md)):**
  - **`India-confirmed`** (explicit India text cue — never names/language/standalone `GPay`): **26/982 (2.6%)**
  - **`Global/other`** (explicit non-India currency/country/rail): **76/982 (7.7%)**
  - **`Unknown`** (insufficient reliable evidence): **880/982 (89.6%)** *(even though 724 came from `storefront=in`)*
  - *Why earlier notes said `29` vs `26` (`v1` → `v2.0-strict` reconciliation):* Earlier `v1` ingestion regex counted **29/982** India markers because it matched standalone `"GPay"` / `"Google Pay"`, which operates globally. `v2.0-strict` reclassified **3** records from `India → Unknown` (**`GP0222`** `"gpay"`, **`AS0061`** `"Gpay"`, **`AS0085`** `"google pay"`) and **28** records from `Unknown → Global/other` (`$`, `€`, `£`, `USD`, `UK`, `Venmo`, `Zelle`, etc.) — **31 total reclassifications**. Global/other and Unknown patterns are **never** described as Indian user behavior.*
- **Complaint Bias Check:** 44.3% of rated app-store reviews are 1★ (heavily driven by free-tier caps & paywalls). `paywall_limits` (**26.8%**, 263/982) is isolated from settlement themes (and strictly excluded from `coordination`), and **20 smooth/fast-settlement praise records** are tracked separately as counter-evidence.

---

## Golden-Set Validation (`n=20` Untouched Frozen Golden Set)

**Versions:** Dataset `raw-982-cleaned-v1` · Golden Set `golden-20-frozen-v1` (SHA-256 unchanged: `1DF094E5C957E8D856EA45D683AED13BFECFB515465F6FFF5077BA28C1E8C4BC`) · Model `openai/gpt-oss-120b` (Groq, `temperature=0.0`) · Prompt `v2.0` · Taxonomy `v2.0` ([theme_taxonomy.md](docs/theme_taxonomy.md)).

Evaluated via `python src/evaluate.py` against [golden_set.csv](evaluation/golden_set.csv) (see [evaluation_results.json](evaluation/evaluation_results.json) and [ai_evidence_log.md](docs/ai_evidence_log.md)):

| System | Schema Valid | Relevance Acc | Relevance F1 | Theme Acc | Macro-P | Macro-R | Macro-F1 | Geography Acc | Continuous Quote Fidelity | Unsupported Inference | Partially Supported |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Rule-Based Baseline** | 100.0% | 85.0% | 91.4% | 45.0% | 54.4% | 44.4% | 45.1% | 95.0%* | n/a | *Not evaluated* | *Not evaluated* |
| **Groq `v1.0` (Before Fix)** | 100.0% | 85.0% | 91.9% | 50.0% | 41.7% | 48.1% | 43.6% | 65.0% | 85.0% (17/20) | *Not evaluated* | *Not evaluated* |
| **Groq `v2.0` (After Fix)** | **100.0%** | **95.0%** | **97.0%** | **70.0%** | **75.9%** | **75.9%** | **72.2%** | **80.0%** | **95.0% (19/20)** | **0.0% (0/20)**† | **20.0% (4/20)**† |

> **Critical Metric Clarity:** **`97.0%` (`96.97%` exact) is binary *Relevance F1*** (identifying whether a record relates to shared expenses/settlement), **NOT overall classification accuracy**. **Theme exact-match accuracy is `70.0%`**, **Macro-F1 is `72.2%`**, and **Geography accuracy is `80.0%`**.

† **Claim-Support Review Status (`n=20` in [claim_verification.csv](evaluation/claim_verification.csv)) — Independent human review completed:** The Fellow personally reviewed all 20 rows and replaced prior agent-assisted notes with their own verdicts: `Supported`: **16 (80.0%)** · `Partially supported`: **4 (20.0%)** (`GP0005`, `AS0088`, `AS0242`, `AS0246`) · `Unsupported`: **0 (0.0%)** · `Unable to determine`: **0 (0.0%)**. *(Separately, the automated heuristic screen [unsupported_inference_screen.json](evaluation/unsupported_inference_screen.json) flags **`5/20` (`25.0%`)** records — including `AS0075` bare feature question — for reviewer awareness; kept side-by-side for full transparency.)*

**Geography `3×3` Confusion Matrix — Groq `v2.0` (`rows=Human, cols=Predicted`):**
`India → India: 3, Unknown: 3` · `Global/other → Global/other: 1, Unknown: 1` · `Unknown → Unknown: 12` (**0 false positives**).

*\*Baseline hit 95% partly by matching standalone `"gpay"` (`GP0222`). Taxonomy `v2.0` strictly refuses to infer geography from names, language/slang alone (`GP0067` `"bhai saab"`), or ambiguous global platforms (`GP0222` `"gpay"`), trading recall for precision. Remaining true miss: `AS0082` (lowercase `"rs"`).*

> **Unsupported Inference Integrity Rule:** Hardcoded `0%` and quote-match proxies were removed. Rates are computed **exclusively** from claim-support labels (`Supported` / `Partially supported` / `Unsupported` / `Unable to determine`) inside [claim_verification.csv](evaluation/claim_verification.csv) (`unsupported / total_reviewed × 100`; partially supported reported separately). The evaluator returns **`Not evaluated`** whenever unreviewed. **Current status: Independent human review completed** (`0.0%` [0/20] unsupported — a tested human-reviewed zero, NOT a placeholder — and `20.0%` [4/20] partially supported).
>
> *Caveat:* A 20-record golden set surfaces failure modes and validates workflow design; it is **not** statistically sufficient to claim population-level accuracy (1 record = ±5.0% shift).

### Real Error Corrections Logged (`evaluation/correction_log.csv`)
1. `GP0047`: `"delay of 10 second"` flagged `coordination` → corrected to `paywall_limits` (countdown timer).
2. `GP0060`: `"end of month apartment"` flagged `coordination` → corrected to `paywall_limits` (4/day cap).
3. `GP0064`: `"1 month ... issues regarding calculation"` flagged `coordination` → corrected to `trust_accuracy`.
4. `AS0088`: flagged `settlement_responsibility` → corrected to `coordination` (expected GPay/PhonePe handoff).
5. `GP0067`: flagged `Unknown` geography → corrected to `India` (colloquial Hinglish `"bhai saab"`).

---

## Opportunity Comparison (`outputs/opportunity_report.csv`)

> **Interpretation Guardrail:** Weighted scores (e.g., **`4.20 / 5`**) are **structured prioritisation judgements** — **NOT** objectively measured probabilities of success or proven causal impact.

Formula: `Score = 0.20F + 0.20S + 0.25M + 0.20C + 0.15E` (scale `1–5`; full 1–5 definitions and per-score evidence IDs live in [opportunity_scoring_rubric.md](docs/opportunity_scoring_rubric.md) and `outputs/opportunity_report.json`).

**Who Assigned These Scores?**
- **`F` (Frequency):** Computed **programmatically** from **full-corpus Groq `v2.0`-prompt LLM counts (`n=954` analytical-ready records in `data/validated/groq_extracted_v3.csv`)** adjusted by measured per-class precision from the frozen `n=20` golden set (`hits × precision / 954`: `≥2.5% → 5`, `≥2.0% → 4`, `≥1.5% → 3`, `≥1.0% → 2`, `<1.0% → 1`). *Caveat: precision `P` comes from `n=20`, so raw unadjusted `n=954` counts are shown right beside adjusted counts.*
- **`S`, `M`, `C`, `E`:** **JUDGEMENT** — Initial **structured PM judgement drafted with AI assistance and confirmed as-is by the Fellow** (`single-rater calibration; re-check after Part 3 interviews` — not blind multi-rater scored). Each dimension carries explicit evidence IDs and rationale in `outputs/opportunity_report.json` and on `/prioritisation`.

**Paywall Contamination Fix:** Tightened `paywall_limits` (`263/982`, `26.8%` rule-based; **`345/954`, `36.2%` full-corpus LLM**) and removed generic words (`delay`, `month`, `week`, `wait`, `never`) from `coordination`. Every `paywall_limits` record is strictly excluded from `coordination`, dropping noisy keyword `coordination` hits from `97/982 (9.9%)` → **`8/982 (0.8%)`** (**0 paywall overlap**).

| Rank | Potential Opportunity | LLM Adj. (`hits×P / n=954`) | Cleaned Keyword (`n=982`) | Curated (`n=30`) | F / S·M·C·E *(Auto / Judgement)* | Judgement Score / 5 | Constraint Fit |
|---:|---|---:|---:|---:|---|---:|---|
| 1 | **Payment recording gaps (external / partial / bundled)** | 28×100% = **28.00** (2.94%) | 5/982 (0.5%) | 5/30 (16.7%) | 5 / 4·4·4·4 | **4.20** | Compliant |
| 2 | **Trust in balance accuracy & reconciliation** | 17×50% = **8.50** (0.89%) | 26/982 (2.6%) | 4/30 (13.3%) | 1 / 5·5·5·4 | **4.05** | Compliant |
| 3 | **Settlement responsibility confusion (H6 / Simplify Debts)** | 11×100% = **11.00** (1.15%) | 18/982 (1.8%) | 2/30 (6.7%) | 2 / 4·4·5·3 | **3.65** | Compliant |
| 4 | **Balance clarity & 'your share' label confusion** | 24×33.3% = **8.00** (0.84%) | 14/982 (1.4%) | 6/30 (20.0%) | 1 / 4·4·5·4 | **3.60** | Compliant |
| 5 | **Coordination & social awkwardness (non-automated)** | 16×100% = **16.00** (1.68%) | **8/982 (0.8%)** | 2/30 (6.7%) | 3 / 4·4·3·3 | **3.45** | Compliant (no auto-nudges) |
| 6 | **Expense splitting fairness & entry complexity** | 21×100% = **21.00** (2.20%) | 17/982 (1.7%) | 3/30 (10.0%) | 4 / 3·3·4·3 | **3.40** | Compliant |
| 7 | **Native UPI / in-app payment integration** | 37×50% = **18.50** (1.94%) | 63/982 (6.4%) | 1/30 (3.3%) | 3 / 3·3·1·2 | **2.45** | **Restricted / Out of Scope** |

**Sensitivity Check — Weights + `±1` Score Perturbations (see [opportunity_sensitivity_report.md](outputs/opportunity_sensitivity_report.md)):**
- **Plain verdict — Does `#1` (`OPP4`) change?**
  - **Weight changes:** **YES** — `3/6` scenarios keep `OPP4` `#1`, while **`3/6` flip `#1` to `OPP1`** (`Evidence-First` `4.20`, `Strict Controllability` `4.50`, `Impact / Metric-First` `4.55`).
  - **Single-score `±1` (OAT):** **YES** (`5/61` tests flip `#1` to `OPP1`, e.g., `OPP4 F: 5→4`).
  - **Pairwise `±1` shifts (`#1` `−1` AND runner-up `+1`):** **YES** (`102/125` combinations flip `#1`, e.g., `OPP4 F −1 & OPP1 F +1 → OPP1 wins 4.25 vs 4.00`).
- **Why this matters:** Scaling from `n=20` → **`n=954`** elevated **`OPP4` (Payment recording gaps, `28/954` — 5.6× more hits than regex caught!)** to **`#1` (`4.20/5`)**, while putting **`OPP1` (Trust in balance accuracy, `4.05/5`)** just `0.15` behind. Public feedback alone cannot break that tie — **Part 3 India interviews** must validate which blocker drives >7-day delays.

**Key Unbiased Finding:** Initial hypothesis **H6 (`3.65/5`, `#3`) did NOT rank #1** — and was the **smallest settlement theme at full `n=954` scale (`11/954`)**. **Payment recording gaps (`4.20/5`)** and **Trust in balance accuracy (`4.05/5`)** lead. **Intentional >7-day cycles** (`AS0500`, `AS0058`) must be separated from friction delays in primary interviews.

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
- **Next.js security patch:** Already upgraded to patched **`next@14.2.35`** in `web/package.json`.

## Known Limitations
- Public posts over-represent vocal complaints and omit silent fast settlements.
- **Limited India-confirmed evidence (`26 / 982`, `2.6%`):** `880 / 982` (`89.6%`) have `Unknown` geography and `76 / 982` (`7.7%`) are `Global/other` (`0` discarded). Therefore, this dataset **cannot reliably establish Indian user behaviour**. A small subset of explicitly India-confirmed feedback suggests demand for clearer settlement closure and payment handoff; further India-specific research (Part 3 interviews + verbatim Reddit/YouTube additions) is required. *(Legacy `v1` ingestion regex reported `29` India markers only because it counted 3 standalone GPay/Google Pay reviews — `GP0222`, `AS0061`, `AS0085` — reclassified to `Unknown` under `v2.0-strict`.)*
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
