# Opportunity Scoring Rubric & Provenance (`v1.0`)

> **Interpretation Guardrail:** Weighted scores (e.g., **`4.45 / 5`**) are **structured prioritisation judgements** used to compare candidate opportunities transparently under hard assignment constraints. They are **NOT** objectively measured probabilities of success, validated causal effects, or statistical confidence scores.

## Who Assigned These Scores? (Scoring Provenance)
- **`F` (Frequency):** **Computed programmatically** by `src/generate_opportunity_report.py:freq_score_from_clean_hits()` from cleaned unique keyword hits out of `n=982` (`paywall_limits` strictly excluded from `coordination`).
- **`S` (Severity), `M` (7-Day Metric Relevance), `C` (Controllability), `E` (Evidence Strength):** **Initial structured PM judgement drafted with AI assistance** (`agent-assisted draft; independent Fellow / stakeholder calibration recommended before final submission`). They have **not** been blind-scored independently by multiple PM reviewers.
- **Weighting Formula:** `Score = 0.20F + 0.20S + 0.25M + 0.20C + 0.15E` (scale `1–5`). `M` receives the highest weight (`0.25`) because the graduation project goal is specifically improving the **7-day full settlement rate**.

---

## 1–5 Rubric Definitions

### `F` — Frequency *(Programmatic, Unique Keyword IDs out of `n=982`)*
| Score | Threshold | Share of `n=982` | Meaning |
|---:|---|---:|---|
| **5** | `≥ 100` unique IDs | `≥ 10.2%` | Very widespread in public corpus *(none of the 7 settlement opps reach 5 after isolating `paywall_limits` = 263/982)* |
| **4** | `50–99` unique IDs | `5.1%–10.1%` | High public mention volume |
| **3** | `20–49` unique IDs | `2.0%–5.0%` | Recurring across multiple threads/reviews |
| **2** | `10–19` unique IDs | `1.0%–1.9%` | Moderate/niche public mention volume |
| **1** | `< 10` unique IDs | `< 1.0%` | Low mention volume after cleaning noise |

*Caveat:* Public mention frequency is **not** population-level prevalence (44.3% of rated app-store reviews are 1★).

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

## Sensitivity Analysis (Weight-Change Check)
To test whether rankings depend excessively on the default weights (`20F / 20S / 25M / 20C / 15E`), `src/generate_opportunity_report.py` runs **6 weight scenarios** programmatically:
1. **Default Balanced:** `20F / 20S / 25M / 20C / 15E`
2. **Equal Weights:** `20F / 20S / 20M / 20C / 20E`
3. **Frequency-Heavy:** `50F / 15S / 15M / 10C / 10E`
4. **Evidence-First:** `10F / 15S / 15M / 20C / 40E`
5. **Strict Controllability:** `10F / 15S / 20M / 45C / 10E`
6. **Impact / Metric-First:** `10F / 35S / 40M / 10C / 5E`

Results are emitted dynamically to `outputs/opportunity_report.json` (`sensitivity_analysis`), `outputs/opportunity_sensitivity_report.md`, and the interactive **Sensitivity Check** panel on `/prioritisation`.

## Calibration Note (Human Review Before Final Submission)
Because `S`, `M`, `C`, and `E` are currently an **agent-assisted structured PM judgement**, the Fellow should review each score against the cited `evidence_ids` (especially `OPP1` vs `OPP2` vs `OPP3`/H6) and update `OPPORTUNITY_SPECS` in `src/generate_opportunity_report.py` if their own judgement differs — then re-run `python src/generate_opportunity_report.py`. Note also that curated metadata for `GP0222` retains its historical `v1` `India` tag inside `curated_ai_extraction.json`, whereas strict `v2.0` geography rules classify standalone `"gpay"` as `Unknown` (`outputs/geography_stratified_report.md`).
