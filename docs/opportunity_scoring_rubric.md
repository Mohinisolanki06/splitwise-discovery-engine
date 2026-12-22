# Opportunity Scoring Rubric & Provenance (`v1.0`)

> **Interpretation Guardrail:** Weighted scores (e.g., **`4.45 / 5`**) are **structured prioritisation judgements** used to compare candidate opportunities transparently under hard assignment constraints. They are **NOT** objectively measured probabilities of success, validated causal effects, or statistical confidence scores.

## Who Assigned These Scores? (Scoring Provenance)
- **`F` (Frequency):** **Computed programmatically** by `src/generate_opportunity_report.py:freq_score_from_adjusted_llm_pct()` from **Groq `v2.0` LLM counts adjusted by measured per-class precision** (`hits × precision / n_llm`).
  - *Critical caveat:* Currently `groq_extracted_v2.csv` covers only **`n=20` golden-set records** — so `hits × precision` equals the exact in-sample TP count, **NOT** an out-of-sample corpus prevalence estimate. Re-run `python src/extract_problems.py --all --out-prefix groq_extracted_v2` to scale the exact same formula to `n=954`.
- **`S` (Severity), `M` (7-Day Metric Relevance), `C` (Controllability), `E` (Evidence Strength):** **JUDGEMENT — Initial structured PM judgement drafted with AI assistance** (`agent-assisted draft; independent Fellow / stakeholder calibration pending`). They have **not** been blind-scored independently by multiple PM reviewers.
- **Weighting Formula:** `Score = 0.20F + 0.20S + 0.25M + 0.20C + 0.15E` (scale `1–5`). `M` receives the highest weight (`0.25`) because the graduation project goal is specifically improving the **7-day full settlement rate**.

---

## 1–5 Rubric Definitions

### `F` — Frequency *(Programmatic, Precision-Adjusted LLM Share: `hits × precision / n_llm`)*
| Score | Threshold | Meaning |
|---:|---|---|
| **5** | `≥ 20.0%` adjusted LLM share | Very widespread across precision-adjusted LLM classifications |
| **4** | `15.0%–19.9%` adjusted LLM share | High share (e.g., `payment_recording`: `3/20 × 100% = 3.00`, `15.0%`) |
| **3** | `10.0%–14.9%` adjusted LLM share | Recurring (e.g., `trust_accuracy`: `4/20 × 50% = 2.00`, `10.0%`; `H6`: `2/20 × 100% = 2.00`, `10.0%`) |
| **2** | `5.0%–9.9%` adjusted LLM share | Lower share after precision adjustment (e.g., `balance_clarity`: `3/20 × 33.3% = 1.00`, `5.0%`) |
| **1** | `< 5.0%` adjusted LLM share | Rare / negligible after precision adjustment |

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
2. **One-at-a-time (OAT) `±1` score perturbations** on every opportunity × dimension (`64` tests, clamped to `[1, 5]`).
3. **Pairwise `±1` judgement shifts** (`#1` drops `−1` on one dimension while a runner-up gains `+1` on one dimension — `140` tests).

**Plain finding:** `#1` (`OPP1`) **DOES change** under `Frequency-Heavy` weight (`5/6` scenarios keep `OPP1` `#1`; `Freq-Heavy` flips `#1` to `OPP4`!) and under `7/140` pairwise `±1` shifts (`OPP4` overtakes `OPP1`, e.g., `OPP1 M −1 & OPP4 M +1 → OPP4 wins 4.25 vs 4.20`). `#1` does **NOT** change under any single-score `±1` shift (`0/64` OAT tests).

Results are emitted dynamically to `outputs/opportunity_report.json` (`sensitivity_analysis`), `outputs/opportunity_sensitivity_report.md`, and the interactive **Sensitivity Check** panel on `/prioritisation`.

## Calibration Note (Human Review Before Final Submission)
Because `S`, `M`, `C`, and `E` are currently an **agent-assisted structured PM judgement**, the Fellow should review each score against the cited `evidence_ids` (especially `OPP1` vs `OPP2` vs `OPP3`/H6) and update `OPPORTUNITY_SPECS` in `src/generate_opportunity_report.py` if their own judgement differs — then re-run `python src/generate_opportunity_report.py`. Note also that curated metadata for `GP0222` retains its historical `v1` `India` tag inside `curated_ai_extraction.json`, whereas strict `v2.0` geography rules classify standalone `"gpay"` as `Unknown` (`outputs/geography_stratified_report.md`).
