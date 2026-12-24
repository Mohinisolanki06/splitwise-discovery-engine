# Opportunity Scoring Rubric & Provenance (`v1.0`)

> **Interpretation Guardrail:** Weighted scores (e.g., **`4.45 / 5`**) are **structured prioritisation judgements** used to compare candidate opportunities transparently under hard assignment constraints. They are **NOT** objectively measured probabilities of success, validated causal effects, or statistical confidence scores.

## Who Assigned These Scores? (Scoring Provenance)
- **`F` (Frequency):** **Computed programmatically** by `src/generate_opportunity_report.py:freq_score_from_adjusted_llm_pct()` from **full-corpus Groq `v2.0`-prompt LLM counts (`groq_extracted_v3.csv`, `n=954` analytical-ready records)** adjusted by measured per-class precision from the frozen `n=20` golden set (`hits × precision / 954`).
  - *Critical caveat:* Per-class precision `P` is measured on the small frozen **`n=20` golden set** (1 record shifts `P`). Raw unadjusted `n=954` counts are always displayed alongside adjusted counts so reviewers can compare both!
- **`S` (Severity), `M` (7-Day Metric Relevance), `C` (Controllability), `E` (Evidence Strength):** **JUDGEMENT — Initial structured PM judgement drafted with AI assistance and confirmed as-is by the Fellow** (`single-rater calibration; not blind multi-rater scored; re-check after Part 3 primary interviews`).
- **Weighting Formula:** `Score = 0.20F + 0.20S + 0.25M + 0.20C + 0.15E` (scale `1–5`). `M` receives the highest weight (`0.25`) because the graduation project goal is specifically improving the **7-day full settlement rate**.

---

## 1–5 Rubric Definitions

### `F` — Frequency *(Programmatic, Precision-Adjusted Full-Corpus LLM Share: `hits × precision / 954`)*
Calibrated for `n=954` analytical-ready records where `paywall_limits` (`36.2%`) and `usability` (`33.9%`) dominate total volume and individual settlement-journey themes span `~0.8%–3.0%`:

| Score | Threshold | Meaning |
|---:|---|---|
| **5** | `≥ 2.5%` adjusted share (`≥24/954`) | Highest in-scope settlement share (e.g., `payment_recording`: `28/954 × 100% = 28.00`, `2.94%`) |
| **4** | `2.0%–2.49%` adjusted share | High share (e.g., `expense_splitting`: `21/954 × 100% = 21.00`, `2.20%`) |
| **3** | `1.5%–1.99%` adjusted share | Recurring (e.g., `coordination`: `16/954 × 100% = 16.00`, `1.68%`; `payment_friction`: `37×50% = 18.50`, `1.94%`) |
| **2** | `1.0%–1.49%` adjusted share | Lower share (e.g., `H6 / settlement_responsibility`: `11/954 × 100% = 11.00`, `1.15%`) |
| **1** | `< 1.0%` adjusted share | Low precision-adjusted share (e.g., `trust_accuracy`: `17×50% = 8.50`, `0.89%`; `balance_clarity`: `24×33.3% = 8.00`, `0.84%`) |

*Caveat:* Raw keyword hits (`n=982`, paywall excluded from `coordination`) and curated reads (`n=30`) remain visible beside the precision-adjusted LLM column so reviewers can triangulate across all three pools.

### `S` — Severity *(User Impact on Completing Settlement)*
| Score | Criterion | Meaning |
|---:|---|---|
| **5** | `≥ 3` curated `high`-severity cases **and** ≥50% high-severity share | Stops or invalidates settlement itself — users refuse or cannot finalize balances |
| **4** | `≥ 1` curated `high`-severity case **or** multiple `medium` cases of stalled settlement | Major settlement friction, hesitation, manual rework, or awkward follow-up |
| **3** | Mostly `medium`/`low` severity; workaround exists | Moderate workflow annoyance without blocking final settlement agreement |
| **2** | Mostly `low` severity / preference requests | Minor inconvenience or nice-to-have clarity enhancement |
| **1** | Cosmetic / negligible | Minimal impact on user ability to settle |

### `M` — 7-Day Metric Relevance *(Plausible Causal Link — Hypothesis, Not Proven)*
| Score | Criterion | Meaning |
|---:|---|---|
| **5** | Direct pre-payment gatekeeper | Users report pausing, disputing, or halting payment right at the settle decision until resolved |
| **4** | Strong settlement-cycle link | Plausibly stalls agreement, leaves off-app payments unrecorded, or slows follow-up past 7 days |
| **3** | Indirect / upstream or unproven | Affects entry effort or is a feature request whose 7-day delay link is unestablished *(request ≠ root cause)* |
| **2** | Weak / tangential | Rarely changes whether balances close within 7 days |
| **1** | Unrelated | No plausible path to 7-day full settlement |

### `C` — Controllability *(Feasibility Within Hard Assignment Constraints)*
| Score | Criterion | Meaning |
|---:|---|---|
| **5** | Pure read / explain / label / audit UI | Fully controllable with zero payment, reminder, incentive, or contact changes |
| **4** | In-app recording or input-parsing UX | Mostly controllable; minor workflow/edge-case complexity; constraint-safe |
| **3** | Partially controllable (social boundary) | Limited to user-initiated summaries only — **automated debtor reminders are prohibited** |
| **2** | Low controllability | Depends largely on external banks, apps, or user liquidity outside Splitwise |
| **1** | **Out of Scope / Prohibited** | Requires prohibited changes (UPI/payment integration, moving money, holding credentials, incentives, auto-nudges) |

### `E` — Evidence Strength *(Cross-Source Quality, Triangulation & Counter-Evidence)*
| Score | Criterion | Meaning |
|---:|---|---|
| **5** | Public triangulation + India-specific proof + **primary interviews/behavioral data** | *Reserved — NO opportunity receives `5/5` on public feedback alone!* |
| **4** | Corroborated across all **3** pools (`n=982`, `n=20` Groq `v2.0`, `n=30` curated) with `≥4` curated reads or `≥20` clean hits | Strong public qualitative + multi-pool support, still missing primary causal validation |
| **3** | Moderate qualitative clarity (`2–3` curated reads) **or** mixed counter-evidence | Useful hypothesis but smaller hit count or notable positive counter-examples |
| **2** | Weak / ambiguous causal evidence | Mostly bare feature requests or `<2` curated reads; no proof of delayed settlement |
| **1** | Anecdotal / unverified | Single mention or unsubstantiated assumption |

---

## Sensitivity Analysis (Weights + `±1` Score Perturbations)
`src/generate_opportunity_report.py` tests **three** layers of sensitivity:
1. **6 weight scenarios** (Default, Equal, Frequency-Heavy, Evidence-First, Strict Controllability, Impact/Metric-First).
2. **One-at-a-time (OAT) `±1` score perturbations** on every opportunity × dimension (`61` tests, clamped to `[1, 5]`).
3. **Pairwise `±1` judgement shifts** (`#1` drops `−1` on one dimension while a runner-up gains `+1` on one dimension — `120` tests).

**Plain finding:** At full `n=954` LLM scale with **row-level model-matched precision**, `#1` (`OPP4`: `4.20/5`) and `#2` (`OPP1`: `4.05/5`) sit in a **close dead heat (`0.15` gap)**: `#1` flips to `OPP1` under `3/6` weight scenarios (Evidence-First `4.20`, Strict Controllability `4.50`, Impact/Metric-First `4.55`), `5/61` OAT `±1` tests (e.g., `OPP4 F: 5→4`), and `99/120` pairwise `±1` shifts — proving Part 3 India interviews are required to separate `OPP4` vs `OPP1`.

Results are emitted dynamically to `outputs/opportunity_report.json` (`sensitivity_analysis`), `outputs/opportunity_sensitivity_report.md`, and the interactive **Sensitivity Check** panel on `/prioritisation`.

## Calibration Note (Human Review Before Final Submission)
Because `S`, `M`, `C`, and `E` are currently an **agent-assisted structured PM judgement**, the Fellow should review each score against the cited `evidence_ids` (especially `OPP1` vs `OPP2` vs `OPP3`/H6) and update `OPPORTUNITY_SPECS` in `src/generate_opportunity_report.py` if their own judgement differs — then re-run `python src/generate_opportunity_report.py`. Note also that curated metadata for `GP0222` retains its historical `v1` `India` tag inside `curated_ai_extraction.json`, whereas strict `v2.0` geography rules classify standalone `"gpay"` as `Unknown` (`outputs/geography_stratified_report.md`).
