# Geography-Stratified Evidence Report (`v2.0-strict`)

**Total retained records:** **982** (`0` discarded)  
**India-confirmed (explicit text evidence):** **26/982 (2.6%)**  
**Global/other (explicit non-India evidence):** **76/982 (7.7%)**  
**Unknown (insufficient reliable evidence):** **880/982 (89.6%)**  
**Reclassified from v1 ingestion regex:** 31 record(s) (3 `India → Unknown` + 24 `Unknown → Global/other`).

> **Critical Interpretation Rule:** Because the majority of records have `Unknown` geography, this corpus **cannot reliably establish Indian user behaviour**. A small subset of explicitly India-confirmed feedback suggests demand for clearer settlement closure and payment handoff. Further India-specific research is required. Global/other and Unknown records are preserved as product-UX comparison evidence, **never** presented as Indian user behavior.

## Why Earlier Notes Said `29` India Markers vs `26` Confirmed Here (`v1` → `v2.0-strict`)
Earlier `v1` ingestion regex counted **29/982** India markers because it matched standalone `GPay` / `Google Pay`, which operates globally. `v2.0-strict` moved those **3** records to `Unknown`:

- **`GP0222`** (`India → Unknown`): `ambiguous_multi_country_platform: 'gpay'`
- **`AS0061`** (`India → Unknown`): `ambiguous_multi_country_platform: 'Gpay'`
- **`AS0085`** (`India → Unknown`): `ambiguous_multi_country_platform: 'google pay'`

The remaining **24** reclassifications moved explicit non-India cues (`$`, `€`, `£`, `USD`, `UK`, `Venmo`, `Zelle`, etc.) from `Unknown → Global/other` (`3 + 24 = 31` total).

## Side-by-Side Theme Distribution Across Cohorts
| Theme | India-confirmed (n=26) | Global/other (n=76) | Unknown (n=880) |
|---|---:|---:|---:|
| Paywall / Free-tier Limits | 11/26 (42.3%) | 23/76 (30.3%) | 312/880 (35.5%) |
| Usability & UX | 3/26 (11.5%) | 12/76 (15.8%) | 308/880 (35.0%) |
| Other / General | 1/26 (3.8%) | 9/76 (11.8%) | 101/880 (11.5%) |
| Insufficient Evidence | 0/26 (0.0%) | 2/76 (2.6%) | 46/880 (5.2%) |
| Payment Friction (UPI / Rail) | 8/26 (30.8%) | 17/76 (22.4%) | 12/880 (1.4%) |
| Payment Recording | 1/26 (3.8%) | 8/76 (10.5%) | 19/880 (2.2%) |
| Balance Clarity | 0/26 (0.0%) | 0/76 (0.0%) | 24/880 (2.7%) |
| Expense Splitting | 1/26 (3.8%) | 1/76 (1.3%) | 19/880 (2.2%) |
| Trust & Accuracy | 1/26 (3.8%) | 0/76 (0.0%) | 16/880 (1.8%) |
| Coordination & Reminders | 0/26 (0.0%) | 2/76 (2.6%) | 14/880 (1.6%) |
| Settlement Responsibility | 0/26 (0.0%) | 2/76 (2.6%) | 9/880 (1.0%) |
