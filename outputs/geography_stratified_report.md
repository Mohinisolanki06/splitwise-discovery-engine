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
| Other / General | 1/26 (3.8%) | 18/76 (23.7%) | 499/880 (56.7%) |
| Paywall / Free-tier Limits | 11/26 (42.3%) | 25/76 (32.9%) | 227/880 (25.8%) |
| Usability & UX | 4/26 (15.4%) | 8/76 (10.5%) | 129/880 (14.7%) |
| Payment Friction (UPI / Rail) | 16/26 (61.5%) | 35/76 (46.1%) | 12/880 (1.4%) |
| Trust & Accuracy | 2/26 (7.7%) | 4/76 (5.3%) | 20/880 (2.3%) |
| Settlement Responsibility | 2/26 (7.7%) | 4/76 (5.3%) | 12/880 (1.4%) |
| Expense Splitting | 2/26 (7.7%) | 2/76 (2.6%) | 13/880 (1.5%) |
| Balance Clarity | 0/26 (0.0%) | 0/76 (0.0%) | 14/880 (1.6%) |
| Coordination & Reminders | 1/26 (3.8%) | 0/76 (0.0%) | 7/880 (0.8%) |
| Payment Recording | 0/26 (0.0%) | 2/76 (2.6%) | 3/880 (0.3%) |
