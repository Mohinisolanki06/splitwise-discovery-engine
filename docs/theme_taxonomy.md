# Theme & Geography Taxonomy Specification (`v2.0`)

**Taxonomy Version:** `2.0`  
**Last Updated:** `2026-12-21`  
**Objective Context:** Increase the % of shared expenses fully settled within 7 days of being added (India focus, strict global/unknown honesty).

> **Anti-Leakage Rule:** Taxonomy definitions and tie-breaking rules are written from domain principles only — they do **not** embed specific records or quotes from `evaluation/golden_set.csv`.

---

## 1. Allowed Primary Theme Labels (12 Categories)

Assign **exactly one** `theme` that captures the **primary user friction or experience**. Secondary mentions go in `secondary_themes`. Do **not** force a settlement problem onto positive reviews, ambiguous snippets, or monetization complaints.

| Theme Key | Definition | Inclusion Criteria | Exclusion Criteria |
|---|---|---|---|
| `settlement_responsibility` | Unclear **who** should pay whom or why a debt was redirected to another participant. | Confusion over simplified debt chains (`A owes C instead of B`), assigning expenses to the wrong participant, household/couple pairing rules inside a group. | Clear math mismatch where the recipient *is* known (`trust_accuracy`), inability to afford payment (`financial_availability`), or knowing who to pay but needing to call/message (`coordination`). |
| `balance_clarity` | Trouble **understanding, summarizing, or reviewing** totals, shares, or settled history. | Confusing UI labels (`your share` vs `total paid` vs `remaining balance`), wanting per-member totals, difficulty viewing post-settlement expense history, perceived lack of end-of-group summary/tally. | Explicit claims of arithmetic error or corrupted data (`trust_accuracy`), or confusion strictly about *who* receives payment (`settlement_responsibility`). |
| `trust_accuracy` | User **doubts correctness/integrity** of calculated balances or recorded group data. | Manual calculation contradicts displayed balance, unexplained sudden balance shifts, duplicate/repeating entries caused by open editing corrupting totals, perceived calculation bugs. | Label/definition misunderstanding without doubting ledger integrity (`balance_clarity`), or promotional/ad push notifications unrelated to math (`usability` / `paywall_limits`). |
| `payment_recording` | Friction **logging or reconciling** payments made outside or partially inside the app. | Hard-to-find `Record a payment`, missing partial-payment/payback flow, item-level partial settling, matching bundled external transfers (Venmo/UPI/bank) to Splitwise items, batch-settling multiple members to one payer. | Requests solely to *initiate* UPI/card payments inside the app (`payment_friction`). |
| `coordination` | **Social or communication friction** when getting group members to act on or acknowledge settlement. | Awkwardness asking friends to pay, stalling before settling, having to call/text someone separately to confirm payment handoff, requests for reminders solely because manual follow-up feels awkward. | Technical delay timers/countdowns from free-tier limits (`paywall_limits`), or temporary lack of funds (`financial_availability`). |
| `expense_splitting` | Difficulty or unfairness **dividing an expense at entry time**. | Unequal consumption fairness (e.g., equal splits subsidizing higher spenders), proportional tax/tip splits, confusing split/bifurcation/currency rules during expense entry. | Recording repayments after spending (`payment_recording`), or inability to add >3–4 expenses due to subscription cap (`paywall_limits`). |
| `payment_friction` | Requests for or complaints about **direct payment rails** (UPI, cards, wallets, transfer limits). | Feature requests asking for GPay/PhonePe/UPI/card integration, bank transfer limits, withdrawal speed of in-app pay. *Remember: a feature request alone does not prove root cause of delay.* | Missing redirect causing calling/messaging burden where the *main complaint is social/manual coordination* (`coordination`), or logging external cash payments (`payment_recording`). |
| `financial_availability` | User knows what is owed but **lacks money or liquidity** right now. | Waiting for salary/paycheck, cash crunch, cannot afford to settle immediately. | App confusion, social awkwardness, or recording issues. |
| `paywall_limits` | Complaints about **monetization, ads, free-tier caps, subscriptions, or billing**. | Daily expense caps (3–4/day), mandatory 10-second countdown wait timers before adding an expense, forced Pro trial/upgrade prompts, ads, refund/cancellation billing issues. | General UX bugs unrelated to paywalls/ads (`usability`). |
| `usability` | General **UI, navigation, performance, accessibility, or positive ease-of-use** feedback. | App crashes/hangs, dark mode, screen-reader accessibility, hard-to-find non-payment settings, or **positive reviews praising simplicity/stress-free experience** when no problem is present. | Paywall caps/10s countdown timers/ads (`paywall_limits`), or specific payment-recording UX (`payment_recording`). |
| `other` | Clear Splitwise/shared-expense topic that **does not fit** any defined theme above. | Account deletion, privacy policies, unrelated support inquiries. | Short/ambiguous fragments lacking enough context (`insufficient_evidence`). |
| `insufficient_evidence` | Text is **too vague, ambiguous, or contradictory** to assign a reliable theme without guessing. | Ultra-short praise/complaints ("bad", "fix it", "doesn't work"), garbled text, or conflicting signals with no dominant issue. | Any review with a clearly identifiable primary theme above. |

---

## 2. Tie-Breaking Rules (When Multiple Themes Appear)
1. **Paywall / Free-tier cap / 10-second wait timer** → ALWAYS `paywall_limits` (NOT `usability`, NOT `coordination`).
2. **Known external payment app feature request ONLY** (e.g., "Why no UPI?") → `payment_friction`, `relevance_label = "partially_relevant"`, `relevant = false`, `problem_present = false` (or `true` only if user describes an actual experienced blockage — never treat a bare feature request as proof of delay causation).
3. **Positive review with no problem** (e.g., smooth trip/experience) → `problem_present = false`, `theme = "usability"` (if praising ease/stress-free utility) or `insufficient_evidence` (if generic "good app").
4. **Ambiguous / low-signal review** → Prefer `insufficient_evidence` over guessing.

---

## 3. Geography Classification Rules (`country` + `geography_evidence`)

Exactly three allowed labels:
- **`India`**: Reliable **direct** evidence tying the experience to India:
  - Explicit country/nationality: `India`, `Indian`
  - Indian cities/states/places: `Bengaluru`, `Bangalore`, `Mumbai`, `Delhi`, `Hyderabad`, `Pune`, `Chennai`, `Kolkata`, `Noida`, `Gurgaon`, `Gurugram`, `Goa`, `Jaipur`, `Ahmedabad`, `Kochi`, etc.
  - Indian currency: `₹`, `INR`, `rupee(s)`, `Rs`, `Rs.`, `lakh(s)`, `crore(s)`
  - India-exclusive payment/consumer platforms: `UPI`, `PhonePe`, `Phone Pe`, `Paytm`, `BHIM`, `IMPS`, `NEFT`, `Blinkit`, `Zepto`, `Swiggy`, `Zomato`, `Khatabook`
- **`Global/other`**: Reliable **direct** evidence tying the experience to a non-India geography or region-specific non-India platform:
  - Explicit countries/cities: `US`, `USA`, `UK`, `Canada`, `Australia`, `Germany`, `Europe`, `London`, `New York`, `Frankfurt`, etc.
  - Non-India currencies: `$`, `USD`, `£`, `GBP`, `€`, `EUR`, `AUD`, `CAD`
  - Region-specific non-India rails: `Venmo`, `Zelle`, `Cash App`, `Monzo`, `EC Karte`
- **`Unknown`**: Insufficient reliable evidence.

### Strictly Prohibited Geography Inferences
- **NEVER** infer geography from a person's name (e.g., "Abhinav").
- **NEVER** infer geography from English, Hindi, Hinglish, or any other language **alone** (including colloquial phrases such as `"bhai"` without an India currency/place/platform).
- **NEVER** infer geography from app availability or app-store storefront region alone.
- **NEVER** assume a Splitwise review is from India by default.
- **ALWAYS** populate `geography_evidence` with the exact verbatim cue (or `"none"` when `Unknown`).

> **Integrity Note on Golden Set:** Because `v2.0` strictly enforces "never infer from language alone", records labelled `India` in the original frozen golden set *solely* from a linguistic phrase (without currency/place/India-only app) will honestly appear as a documented disagreement rather than being forced or silently relabelled in `golden_set.csv`.
