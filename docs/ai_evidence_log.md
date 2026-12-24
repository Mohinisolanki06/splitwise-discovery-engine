# AI Evidence Log — Splitwise Discovery Engine

**Status:** Active (`v2.0` evaluation complete on frozen 20-record golden set; **claim-support audit: Independent human review completed** — Fellow personally verified all 20 rows: `16` Supported [`80.0%`], `4` Partially supported [`20.0%`], `0` Unsupported [`0.0%`], `0` Unable to determine; `0` awaiting human sign-off)

## Version Metadata
| Field | Value |
|---|---|
| **Dataset Version** | `raw-982-cleaned-v1` (982 unique verbatim records; 107 exact dupes removed; 0 near-dupes ≥0.72) |
| **Golden Dataset Version** | `golden-20-frozen-v1` (`evaluation/golden_set.csv`, **unchanged** — SHA-256 `1DF094E5C957E8D856EA45D683AED13BFECFB515465F6FFF5077BA28C1E8C4BC`) |
| **Model Name / Provider** | Golden set (`n=20`): `openai/gpt-oss-120b` (`temperature=0.0`, JSON object mode). Full corpus (`n=954`): `qwen/qwen3.8-27b` (`590`, `61.8%`), `openai/gpt-oss-120b` (`360`, `37.7%`), `openai/gpt-oss-20b` (`4`, `0.4%`) — exact model stamped per row. |
| **Prompt Version** | `v2.0` (`prompts/problem_extraction_v2.txt`; zero golden-set examples leaked) |
| **Taxonomy Version** | `2.0` (`docs/theme_taxonomy.md` — 12 themes incl. `other` & `insufficient_evidence`, strict 3-class geography rules) |
| **Evaluation Date** | `2026-12-22` (`openai/gpt-oss-120b` golden set & human claim audit) / `2026-12-24` (`qwen/qwen3.8-27b` golden benchmark) |

---

## 1. Sources & Volume Analyzed
| Source | Unique Records | Method | Notes |
|---|---:|---|---|
| **Apple App Store** | 513 | Official public RSS JSON (`in` + `us`) | 176×1★, 29×2★, 30×3★, 41×4★, 237×5★ (sum = `513`; 7 exact dupes dropped from `520` raw) |
| **Google Play Store** | 311 | `google-play-scraper` (public reviews) | 189×1★, 37×2★, 23×3★, 18×4★, 44×5★ (sum = `311`; 100/100 US/IN overlaps dropped from `411` raw) |
| **Public Forum (Hacker News)** | 158 | Official Algolia HN Search API | Long-form settlement, Simplify Debts & alternatives discussions |
| **Reddit** | 0 verbatim (9 notes separate) | Public JSON (`403`) / RSS (`429`) | Access restrictions respected (not bypassed); excluded from verbatim counts |
| **YouTube** | Pending API key | YouTube Data API v3 (`src/collect_youtube.py`) | Ready to run when `YOUTUBE_API_KEY` is supplied |

Total cleaned: **982 unique verbatim** (`954 analytical-ready`, `28 ultra-short flagged`).

---

## 2. Before vs After Evaluation Metrics (`n=20` Untouched Frozen Golden Set)

| **System** | **Schema Valid** | **Rel. Acc** | **Rel. F1 *(binary)*** | **Theme Acc** | **Macro-P** | **Macro-R** | **Macro-F1** | **Geo Acc** | **Quote Fid.** | **Unsupported** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Rule-Based Baseline** | 100.0% | 85.0% | 91.4% | 45.0% | 54.4% | 44.4% | 45.1% | 95.0%* | n/a | *Not evaluated* |
| **Groq `v1.0` (`120b`, before fix)** | 100.0% | 85.0% | 91.9% | 50.0% | 41.7% | 48.1% | 43.6% | 65.0% | 85.0% (17/20) | *Not evaluated* |
| **Groq `v2.0` (`openai/gpt-oss-120b`, 360/954)** | **100.0%** | **95.0%** | **97.0%** | **70.0%** | **75.9%** | **75.9%** | **72.2%** | **80.0%** | **95.0% (19/20)** | **0.0% (0/20)**† |
| **Groq `v2.0` (`qwen/qwen3.8-27b`, 590/954)** | **100.0%** | 85.0% | 91.9% | **85.0%** | **90.0%** | **89.8%** | **89.6%** | **90.0%** | 90.0% (18/20) | *See note* |

*`qwen/qwen3.8-27b` Golden-Set Notes ([golden_benchmark_qwen_qwen3_8_27b.json](../evaluation/golden_benchmark_qwen_qwen3_8_27b.json)):*
- **Strengths:** `+15.0 pts` Theme Acc (`17/20` vs `14/20`), `+17.4 pts` Macro-F1 (`89.6%` vs `72.2%`), and `+10.0 pts` Geo Acc (`90.0%`: `India 5/6`, `Global/other 1/2`, `Unknown 12/12`, **`0` false positives**). Only 3 theme swaps, all on the `balance_clarity` ↔ `trust_accuracy` boundary (`GP0222`, `GP0273`, `AS0246`).
- **Trade-offs (reported honestly):** Binary Relevance Acc/F1 dropped vs `120b` (`85.0%`/`91.9%` vs `95.0%`/`97.0%`) because `qwen` marked `GP0047`, `GP0060`, and `AS0075` `relevant=True` even though it assigned the **exact right theme** (`paywall_limits`, `paywall_limits`, `payment_friction`). Quote fidelity was `90.0%` (`18/20`; `GP0064`, `GP0067`). `qwen` also inferred `India` on `GP0067` (`"bhai saab"` Hinglish), which is looser than strict anti-language policy `v2.0` (though matching the frozen golden label).
- *Claim-support human audit (`20/20`, `16/4/0/0`) was completed on the `openai/gpt-oss-120b` golden extractions.*

> **Important:** **`96.97%` (`97.0%`) is binary *Relevance F1*, NOT overall classification accuracy.** Report **Theme Exact-Match Accuracy (`70.0%`)**, **Theme Macro-F1 (`72.2%`)**, and **Geography Accuracy (`80.0%`)** separately.
>
> † **Claim-support audit (`evaluation/claim_verification.csv`, `n=20`):** `Supported`: 16 (80.0%) · `Partially supported`: 4 (20.0% — `GP0005`, `AS0088`, `AS0242`, `AS0246`) · `Unsupported`: 0 (0.0%) · `Unable to determine`: 0 (0.0%). **Status: Independent human review completed.** *(0.0% is a tested, human-reviewed zero, NOT an unmeasured placeholder. Automated heuristic screen [unsupported_inference_screen.json](../evaluation/unsupported_inference_screen.json) separately flags `5/20` [`25.0%`] risk cues — including `AS0075` — for transparency.)*

*\*Note: Baseline regex achieved 95% against the original golden set partly because `GP0222` (`"gpay"`) matched the old regex. Taxonomy `v2.0` intentionally tightened geography to prevent false positives from ambiguous global apps or language alone — trading recall for strict trustworthiness.*

### Geography `3×3` Confusion Matrix — Both Dominant Models (`rows=Human, cols=Predicted`)
**`openai/gpt-oss-120b` (`80.0%`, `360/954` corpus)**

| Actual \ Predicted | India | Global/other | Unknown |
|---|---:|---:|---:|
| **India** | **3** | 0 | 3 |
| **Global/other** | 0 | **1** | 1 |
| **Unknown** | 0 | 0 | **12** |

**`qwen/qwen3.8-27b` (`90.0%`, `590/954` corpus)**

| Actual \ Predicted | India | Global/other | Unknown |
|---|---:|---:|---:|
| **India** | **5** | 0 | 1 |
| **Global/other** | 0 | **1** | 1 |
| **Unknown** | 0 | 0 | **12** |

*Both models achieved **zero false-positive** geographic attributions (`0` Unknown mislabelled as India or Global/other).*

---

## 3. Genuine Error & Correction Examples (No Fabricated Records)

### Fixed From `v1.0` → `v2.0` (Taxonomy & Prompt Engineering)
1. **`GP0047` (Google Play)** — *Paywall 10-second timer misclassified*
   - **Rule Baseline:** `coordination` (triggered on `"delay"`) | **Groq v1:** `usability` | **Human Label:** `paywall_limits` (`relevant=false`)
   - **Groq v2:** `paywall_limits` (`relevant=false`) ✅ — Fixed by explicit Taxonomy `v2.0` tie-breaker prioritizing caps/ads/timers.
2. **`GP0060` (Google Play)** — *4-expense daily cap misclassified + stitched quote*
   - **Rule Baseline:** `coordination` (triggered on `"month"`) | **Groq v1:** `usability`, `quote_exact=False` | **Human Label:** `paywall_limits` (`relevant=false`)
   - **Groq v2:** `paywall_limits` (`relevant=false`), `quote_exact=True` ✅ — Fixed both theme and quote fidelity.
3. **`AS0088` (Apple App Store)** — *India platform cue missed in v1*
   - **Groq v1:** `country=Unknown` | **Groq v2:** `country=India`, `geography_evidence="phone pe"` ✅
   - *Remaining theme nuance:* Groq v2 labelled `payment_friction` while human label is `coordination` (user must call/text because redirect is missing).
4. **`AS0402` (Apple App Store)** — *Positive Goa review given problem theme*
   - **Groq v1:** `theme=expense_splitting` (`problem_present=false`) | **Groq v2:** `theme=usability` (`problem_present=false`), `country=India` (`Goa`) ✅
5. **`GP0208` & `AS0163`** — *Clarified `settlement_responsibility` & `balance_clarity` boundaries*
   - Both moved from wrong themes (`balance_clarity` / `payment_recording`) in v1 to exact golden-set matches in v2 ✅.

### Genuine Remaining Errors / Disagreements in `v2.0`
1. **`AS0082` (India miss):** Text says `"2300 rs"` — Groq v2 returned `Unknown` (missed lowercase `"rs"` cue even though prompt allows it). *Action:* Flagged for human override / post-processing cross-check with `src/taxonomy.py:classify_geography_strict`.
2. **`GP0067` (Hinglish & quote mismatch):** Text contains `"bhai saab"` with no currency/city/India-only app. Under strict anti-language-inference rules (`v2.0`), returning `Unknown` is *policy-compliant* even though the frozen golden set has `India`. **We did NOT alter `golden_set.csv`** to inflate accuracy; we document this policy discrepancy transparently for human adjudication. Also the only quote non-exact record (`19/20`).
3. **`GP0222` (ambiguous platform `"gpay"`):** Standalone Google Pay exists globally; returning `Unknown` is conservative per Taxonomy `v2.0`. Documented rather than forcing `India`.
4. **`HN0113` (`Global/other` vs `Unknown`):** Text says `"mid 4 figures"` with no currency symbol or country. Returning `Unknown` is actually stricter/safer than the golden set's `Global/other`.
5. **Borderline multi-theme records (`GP0273`, `AS0246`, `GP0222`, `AS0342`):** Reviews mention *both* trust and balance-clarity cues simultaneously (single-label evaluation penalizes reasonable primary/secondary swaps; `secondary_themes` captures the overlap).

---

## 4. Unsupported Inference Measurement Fix
Previously, `evaluate.py` hardcoded `unsupported_inference_rate = 0.0` for curated extractions and used `quote_exact_match == False` as a rough proxy. **Both were removed.**
- Unsupported inference is now measured **exclusively** from claim-support labels in `evaluation/claim_verification.csv`:
  - `supported` | `partially_supported` | `unsupported` | `unable_to_determine`
- Formula: `Unsupported inference rate = unsupported / total_evaluated × 100` (with `partially_supported` reported separately).
- **Audit Status (`n=20`):** **Independent human review completed** (Fellow personally replaced all 20 agent-assisted notes). Measured counts: `Supported = 16 (80.0%)` · `Partially supported = 4 (20.0%)` · `Unsupported = 0 (0.0%)` · `Unable to determine = 0 (0.0%)`.
- **Automated Heuristic Risk Screen (`src/check_unsupported_inference.py`, kept side-by-side):** Flags `5/20 (25.0%)` records for elevated risk (`AS0075` bare feature question inflated to `severity=high`, `GP0208`/`AS0088`/`HN0061` hedged wording marked `directly_stated`, `GP0067` ellipsis edge case). *(Note: On `AS0075`, the Fellow marked `supported` while the heuristic screen flags it as high-risk; documenting both preserves reviewer transparency.)*
- **Quote-checker Edge Case (`GP0067`):** `quote_exact_match=False` occurred because the *original* review contained literal ellipses (`...`), not because the model stitched sentences together.

---

## 5. Full-Corpus LLM Extraction (`groq_extracted_v3`, `n=954 / 954`)
- **Coverage:** **`954 / 954` (`100.0%`) analytical-ready records** extracted with **Prompt `v2.0`** and Pydantic schema validation (`28` ultra-short reviews remain `low_info_rule_only`, never falsely claimed as LLM-analysed).
- **Per-row model provenance** *(multi-model due to Groq free-tier `200,000 TPD` caps)*: `qwen/qwen3.8-27b`: **`590`** · `openai/gpt-oss-120b`: **`360`** · `openai/gpt-oss-20b`: **`4`**.
- **Verbatim quote exact-match rate:** **`933 / 954` (`97.8%`)** across the full corpus.
- **Reproducible 30-record random spot-check (`seed=42`, [llm_spot_check_30.md](../evaluation/llm_spot_check_30.md)):** **`29 / 30` (`96.7%`) verbatim exact quotes** · `1 / 30` heuristic flag (`AS0360`, ellipsis in source). Manual inspection also noted one minor theme mislabel (`AS0282`: `"The app keeps on hanging and is very slow"` classified `paywall_limits` instead of `usability`).
- **Full-corpus LLM theme totals (`n=954`):** `paywall_limits` `345` (`36.2%`) · `usability` `323` (`33.9%`) · `other` `84` (`8.8%`) · `insufficient_evidence` `48` (`5.0%`) · `payment_friction` `37` (`3.9%`, Out of Scope) · **`payment_recording` `28` (`2.9%`)** · `balance_clarity` `24` (`2.5%`) · `expense_splitting` `21` (`2.2%`) · `trust_accuracy` `17` (`1.8%`) · `coordination` `16` (`1.7%`) · `settlement_responsibility` (H6) `11` (`1.2%`).
- **In-scope settlement subset vs. broad relevance:** `paywall_limits` + `usability` = **`668 / 954` (`70.0%`)**. The **6 in-scope settlement-journey themes** total **`117 / 954` (`12.3%`)** (`154 / 954`, `16.1%` including out-of-scope `payment_friction`).
- **Resulting opportunity ranking (`outputs/opportunity_report.csv`, model-matched precision):** **`OPP4` Payment recording gaps (`4.20/5`, `#1`)** · **`OPP1` Trust in balance accuracy (`4.05/5`, `#2`)** · **`OPP2` Balance clarity (`3.80/5`, `#3`)** · **`OPP3` H6 / Simplify Debts (`3.65/5`, `#4`)** · **`OPP5` Coordination (`3.45/5`, `#5`)** · **`OPP6` Expense splitting (`3.40/5`, `#6`)** · **`OPP7` Native UPI (`2.85/5`, `#7`, Out of Scope)**. `OPP4` and `OPP1` sit in a virtual dead heat (`0.15` gap; Part 3 interviews must break the tie).
- **Per-model golden validation resolved:** Both dominant models are now benchmarked on the untouched frozen `n=20` golden set (`qwen/qwen3.8-27b`: **`85.0%` Theme Acc / `89.6%` Macro-F1 / `90.0%` Geo Acc**; `openai/gpt-oss-120b`: **`70.0%` Theme Acc / `72.2%` Macro-F1 / `80.0%` Geo Acc**). `openai/gpt-oss-20b` (`4/954 = 0.4%`) uses conservative `min(P_120b, P_qwen)` fallback.
- **India-confirmed (`n=26`) in-scope settlement subset:** Only **`3 / 26`** India-confirmed records fall in in-scope settlement themes (`1` `payment_recording`, `1` `trust_accuracy`, `1` `expense_splitting`; `0` H6/balance clarity/coordination; `11` paywall, `8` payment_friction, `3` usability, `1` other). `23/26` have `user_segment=unknown` (`3` `friends`).

---

## 6. Remaining Limitations
- **Small golden set (`n=20`):** One record shifts accuracy by **5.0 percentage points** — insufficient for population-level statistical precision. Per-class precision `P` used to adjust `n=954` opportunity frequency comes from this `n=20` set, so raw unadjusted counts are also displayed.
- **No independent holdout beyond the 20-record set yet:** Although zero golden-set records were leaked into Prompt `v2.0`, iterative prompt tuning after inspecting v1 errors introduces mild indirect overfitting risk. Expand to a fresh 30–50 record holdout before production claims.
- **Multi-model corpus batch:** `groq_extracted_v3` combines 3 Groq models (`qwen/qwen3.8-27b`, `openai/gpt-oss-120b`, `openai/gpt-oss-20b`) stamped per row; golden-set metrics above were measured strictly on `openai/gpt-oss-120b`.
- **Public feedback bias & limited India-confirmed evidence:** 44.3% 1★ ratings; Reddit verbatim access restricted (`403/429`); under strict `v2.0` geography rules, `India-confirmed = 26/982 (2.6%)`, `Global/other = 76/982 (7.7%)`, and `Unknown = 880/982 (89.6%)` (`0` discarded). Earlier `v1` ingestion regex counted `29/982` India markers solely because it matched 3 standalone GPay/Google Pay reviews (`GP0222`, `AS0061`, `AS0085`), which `v2.0-strict` reclassified to `Unknown`. A small subset of explicitly India-confirmed feedback suggests demand for clearer settlement closure and payment handoff; further India-specific research is required. Never treat Global/Unknown records as Indian user behavior.
