# Opportunity Ranking Sensitivity Analysis (Weights + ±1 Score Perturbations)

> **Interpretation Guardrail:** Scores are **structured prioritisation judgements** (`F` programmatic from precision-adjusted full-corpus Groq `v2.0`-prompt counts on `n=954` — with precision `P` measured on the frozen `n=20` golden set; `S/M/C/E` **JUDGEMENT** — AI-assisted PM draft confirmed as-is by Fellow, single-rater) — **NOT** objectively measured probabilities of success.

## Plain Verdict: Does `#1` Change?
**Does #1 (OPP4) change? YES under weight changes (3/6 keep OPP4 #1; flipped by: Evidence-First -> OPP1 (4.20/5), Strict Controllability -> OPP1 (4.50/5), Impact / Metric-First -> OPP1 (4.55/5)); YES under single-score ±1 changes (5/61 OAT tests flip #1, e.g., OPP4 F: 5->4 (-1) -> OPP1); YES under pairwise ±1 judgement shifts (102/125 combinations flip #1, e.g., OPP4 F -1 (5->4) AND OPP1 F +1 (1->2) -> OPP1 wins 4.25 vs 4.00).**

## 1. Weight-Scenario Sensitivity (6 Profiles)

| Opportunity | Default | Equal | Freq-Heavy | Evidence-First | Controllability | Impact-First | Min–Max Rank |
|---|---:|---:|---:|---:|---:|---:|---:|
| **OPP4** Payment recording gaps (external / partial / bundled) | #1 | #1 | #1 | #2 | #4 | #2 | #1–#4 |
| **OPP1** Trust in balance accuracy & reconciliation | #2 | #2 | #5 | #1 | #1 | #1 | #1–#5 |
| **OPP3** Settlement responsibility confusion (H6 / Simplify Debts) | #3 | #4 | #4 | #4 | #3 | #3 | #3–#4 |
| **OPP2** Balance clarity & 'your share' label confusion | #4 | #3 | #7 | #3 | #2 | #4 | #2–#7 |
| **OPP5** Coordination & social awkwardness (non-automated) | #5 | #6 | #3 | #6 | #6 | #5 | #3–#6 |
| **OPP6** Expense splitting fairness & entry complexity | #6 | #5 | #2 | #5 | #5 | #6 | #2–#6 |
| **OPP7** Native UPI / in-app payment integration | #7 | #7 | #6 | #7 | #7 | #7 | #6–#7 |

## 2. One-at-a-Time (OAT) `±1` Score Perturbations (Clamped to `[1, 5]`)
- **Tests run:** `61`
- **#1 flips:** **`5`** (`changes #1? YES`)
  - `OPP4 F: 5->4 (-1)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP4 S: 4->3 (-1)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP4 M: 4->3 (-1)` → **`OPP1`** (4.05 vs 3.95)
  - `OPP4 C: 4->3 (-1)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP1 F: 1->2 (+1)` → **`OPP1`** (4.25 vs 4.20)

## 3. Pairwise `±1` Judgement Shifts (`#1` `-1` AND Runner-Up `+1`)
- **Tests run:** `125`
- **#1 flips:** **`102`** (`changes #1? YES`)
  - `OPP4 F -1 (5->4) AND OPP1 F +1 (1->2)` → **`OPP1`** (4.25 vs 4.00)
  - `OPP4 F -1 (5->4) AND OPP1 E +1 (4->5)` → **`OPP1`** (4.20 vs 4.00)
  - `OPP4 F -1 (5->4) AND OPP3 F +1 (2->3)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP4 F -1 (5->4) AND OPP3 S +1 (4->5)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP4 F -1 (5->4) AND OPP3 M +1 (4->5)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP4 F -1 (5->4) AND OPP3 E +1 (3->4)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP4 F -1 (5->4) AND OPP2 F +1 (1->2)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP4 F -1 (5->4) AND OPP2 S +1 (4->5)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP4 F -1 (5->4) AND OPP2 M +1 (4->5)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP4 F -1 (5->4) AND OPP2 E +1 (4->5)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP4 F -1 (5->4) AND OPP5 F +1 (3->4)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP4 F -1 (5->4) AND OPP5 S +1 (4->5)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP4 F -1 (5->4) AND OPP5 M +1 (4->5)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP4 F -1 (5->4) AND OPP5 C +1 (3->4)` → **`OPP1`** (4.05 vs 4.00)
  - `OPP4 F -1 (5->4) AND OPP5 E +1 (3->4)` → **`OPP1`** (4.05 vs 4.00)

## 4. All-Dimensions `±1` Score Band (Default Weights)

| Opportunity | All `−1` | Base | All `+1` |
|---|---:|---:|---:|
| **OPP4** Payment recording gaps (external / partial / bundled) | 3.20 | **4.20** | 5.00 |
| **OPP1** Trust in balance accuracy & reconciliation | 3.25 | **4.05** | 4.40 |
| **OPP3** Settlement responsibility confusion (H6 / Simplify Debts) | 2.65 | **3.65** | 4.45 |
| **OPP2** Balance clarity & 'your share' label confusion | 2.80 | **3.60** | 4.40 |
| **OPP5** Coordination & social awkwardness (non-automated) | 2.45 | **3.45** | 4.45 |
| **OPP6** Expense splitting fairness & entry complexity | 2.40 | **3.40** | 4.40 |
| **OPP7** Native UPI / in-app payment integration | 1.65 | **2.45** | 3.45 |
