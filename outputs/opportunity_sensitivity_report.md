# Opportunity Ranking Sensitivity Analysis (Weights + ±1 Score Perturbations)

> **Interpretation Guardrail:** Scores (e.g., `4.45/5`) are **structured prioritisation judgements** (`F` programmatic from precision-adjusted Groq `v2.0` counts on `n=20`; `S/M/C/E` **JUDGEMENT** — agent-assisted PM draft pending independent Fellow calibration) — **NOT** objectively measured probabilities of success.

## Plain Verdict: Does `#1` Change?
**Does #1 (OPP1) change? YES under weight changes (5/6 keep OPP1 #1; flipped by: Frequency-Heavy -> OPP4 (4.00/5)); NO under single-score ±1 changes (0/64 OAT tests flip #1); YES under pairwise ±1 judgement shifts (7/140 combinations flip #1, e.g., OPP1 M -1 & OPP4 M +1 -> OPP4 wins 4.25 vs 4.20).**

## 1. Weight-Scenario Sensitivity (6 Profiles)

| Opportunity | Default | Equal | Freq-Heavy | Evidence-First | Controllability | Impact-First | Min–Max Rank |
|---|---:|---:|---:|---:|---:|---:|---:|
| **OPP1** Trust in balance accuracy & reconciliation | #1 | #1 | #2 | #1 | #1 | #1 | #1–#2 |
| **OPP4** Payment recording gaps (external / partial / bundled) | #2 | #2 | #1 | #3 | #4 | #2 | #1–#4 |
| **OPP3** Settlement responsibility confusion (H6 / Simplify Debts) | #3 | #4 | #3 | #4 | #3 | #3 | #3–#4 |
| **OPP2** Balance clarity & 'your share' label confusion | #4 | #3 | #4 | #2 | #2 | #4 | #2–#4 |
| **OPP5** Coordination & social awkwardness (non-automated) | #5 | #5 | #5 | #5 | #6 | #5 | #5–#6 |
| **OPP6** Expense splitting fairness & entry complexity | #6 | #6 | #6 | #6 | #5 | #6 | #5–#6 |
| **OPP7** Native UPI / in-app payment integration | #7 | #7 | #7 | #7 | #7 | #7 | #7–#7 |

## 2. One-at-a-Time (OAT) `±1` Score Perturbations (Clamped to `[1, 5]`)
- **Tests run:** `64`
- **#1 flips:** **`0`** (`changes #1? NO`)

## 3. Pairwise `±1` Judgement Shifts (`#1` `-1` AND Runner-Up `+1`)
- **Tests run:** `140`
- **#1 flips:** **`7`** (`changes #1? YES`)
  - `OPP1 F -1 (3->2) AND OPP4 M +1 (4->5)` → **`OPP4`** (4.25 vs 4.25)
  - `OPP1 S -1 (5->4) AND OPP4 M +1 (4->5)` → **`OPP4`** (4.25 vs 4.25)
  - `OPP1 M -1 (5->4) AND OPP4 F +1 (4->5)` → **`OPP4`** (4.20 vs 4.20)
  - `OPP1 M -1 (5->4) AND OPP4 S +1 (4->5)` → **`OPP4`** (4.20 vs 4.20)
  - `OPP1 M -1 (5->4) AND OPP4 M +1 (4->5)` → **`OPP4`** (4.25 vs 4.20)
  - `OPP1 M -1 (5->4) AND OPP4 C +1 (4->5)` → **`OPP4`** (4.20 vs 4.20)
  - `OPP1 C -1 (5->4) AND OPP4 M +1 (4->5)` → **`OPP4`** (4.25 vs 4.25)

## 4. All-Dimensions `±1` Score Band (Default Weights)

| Opportunity | All `−1` | Base | All `+1` |
|---|---:|---:|---:|
| **OPP1** Trust in balance accuracy & reconciliation | 3.45 | **4.45** | 4.80 |
| **OPP4** Payment recording gaps (external / partial / bundled) | 3.00 | **4.00** | 5.00 |
| **OPP3** Settlement responsibility confusion (H6 / Simplify Debts) | 2.85 | **3.85** | 4.65 |
| **OPP2** Balance clarity & 'your share' label confusion | 2.80 | **3.80** | 4.60 |
| **OPP5** Coordination & social awkwardness (non-automated) | 2.25 | **3.25** | 4.25 |
| **OPP6** Expense splitting fairness & entry complexity | 2.00 | **3.00** | 4.00 |
| **OPP7** Native UPI / in-app payment integration | 1.45 | **2.25** | 3.25 |
