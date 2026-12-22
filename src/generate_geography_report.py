"""Generate strictly separated India vs Global/other vs Unknown evidence report.

Rules strictly enforced:
- Uses `taxonomy.classify_geography_strict()` (v2.0): NEVER infers geography from
  person names, language alone, app availability, or standalone ambiguous GPay/Google Pay.
- Does NOT discard any records: India + Global/other + Unknown == total corpus (982).
- Never labels Global/other or Unknown patterns as Indian user behavior.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from taxonomy import ALLOWED_GEOGRAPHIES, classify_geography_strict

ROOT = Path(__file__).resolve().parent.parent
DASH_JSON = ROOT / "web" / "src" / "data" / "dashboard_data.json"
OUT_JSON = ROOT / "outputs" / "geography_stratified_report.json"
OUT_CSV = ROOT / "outputs" / "geography_stratified_report.csv"
OUT_MD = ROOT / "outputs" / "geography_stratified_report.md"


def main() -> None:
    dash = json.loads(DASH_JSON.read_text(encoding="utf-8"))
    records = dash["records"]
    total = len(records)

    # Re-apply strict v2.0 geography classification without discarding ANY record.
    reclassified_changes = []
    cohorts: dict[str, list[dict]] = {g: [] for g in ALLOWED_GEOGRAPHIES}
    for r in records:
        full_text = f"{r.get('title', '')} {r.get('text', '')}".strip()
        strict_geo, strict_ev = classify_geography_strict(full_text)
        old_country = r.get("country_v1_ingestion", r.get("country"))
        if strict_geo != old_country:
            reclassified_changes.append({
                "id": r["id"],
                "old_country": old_country,
                "new_country": strict_geo,
                "evidence": strict_ev,
                "excerpt": full_text[:100],
            })
        r["country_v1_ingestion"] = old_country
        r["country"] = strict_geo
        r["geography_evidence"] = strict_ev
        cohorts[strict_geo].append(r)

    assert sum(len(v) for v in cohorts.values()) == total, "No records may be discarded!"

    # Save updated dashboard_data.json totals so UI, explorer filters & exports match 100%.
    dash["totals"]["geo_india"] = len(cohorts["India"])
    dash["totals"]["geo_global"] = len(cohorts["Global/other"])
    dash["totals"]["geo_unknown"] = len(cohorts["Unknown"])
    dash["geography_rules_version"] = "2.0-strict"
    DASH_JSON.write_text(json.dumps(dash, ensure_ascii=False), encoding="utf-8")

    # Build cohort summaries
    all_themes = [t["key"] for t in dash["theme_summary"]]
    theme_labels = dash["theme_labels"]
    cohort_summaries: dict[str, dict] = {}
    csv_rows = []

    for geo in ALLOWED_GEOGRAPHIES:
        items = cohorts[geo]
        n = len(items)
        theme_counts = Counter()
        for r in items:
            for tk in set(r["themes"]):
                theme_counts[tk] += 1
        rel_n = sum(1 for r in items if r["relevance"] == "relevant")
        src_counts = Counter(r["source"] for r in items)
        sent_counts = Counter(r["sentiment"] for r in items)
        rated = [r["rating"] for r in items if isinstance(r["rating"], int)]
        avg_rating = round(sum(rated) / len(rated), 2) if rated else None
        one_star_pct = round(sum(1 for x in rated if x == 1) / len(rated) * 100, 1) if rated else None

        theme_breakdown = []
        for tk in all_themes:
            cnt = theme_counts.get(tk, 0)
            pct = round(cnt / n * 100, 1) if n else 0.0
            theme_breakdown.append({
                "theme_key": tk,
                "label": theme_labels.get(tk, tk),
                "unique_ids": cnt,
                "denominator": n,
                "pct": pct,
            })
            csv_rows.append({
                "geography_cohort": geo,
                "cohort_size": n,
                "theme_key": tk,
                "theme_label": theme_labels.get(tk, tk),
                "unique_ids": cnt,
                "pct_of_cohort": pct,
                "sample_ids": ", ".join(sorted({r["id"] for r in items if tk in r["themes"]})[:8]),
            })
        theme_breakdown.sort(key=lambda x: x["unique_ids"], reverse=True)

        cohort_summaries[geo] = {
            "count": n,
            "share_of_corpus_pct": round(n / total * 100, 1) if total else 0.0,
            "relevant_settlement_count": rel_n,
            "relevant_settlement_pct": round(rel_n / n * 100, 1) if n else 0.0,
            "avg_rating": avg_rating,
            "rated_count": len(rated),
            "one_star_pct": one_star_pct,
            "sources": dict(src_counts),
            "sentiment": dict(sent_counts),
            "sample_ids": [r["id"] for r in items[:15]],
            "top_themes": theme_breakdown,
        }

    report = {
        "rules_version": "2.0-strict (anti-name, anti-language-only, anti-ambiguous-GPay)",
        "total_records": total,
        "records_discarded": 0,
        "reclassified_from_v1_ingestion_count": len(reclassified_changes),
        "reclassified_samples": reclassified_changes,
        "caution": (
            "India-confirmed evidence is a small explicit subset. "
            "Global/other and Unknown cohorts are retained as comparison pools and must NEVER "
            "be described as Indian user behavior."
        ),
        "cohorts": cohort_summaries,
    }
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)

    india_to_unknown = [c for c in reclassified_changes if c["old_country"] == "India" and c["new_country"] == "Unknown"]
    unknown_to_global = [c for c in reclassified_changes if c["old_country"] == "Unknown" and c["new_country"] == "Global/other"]

    md_lines = [
        "# Geography-Stratified Evidence Report (`v2.0-strict`)",
        "",
        f"**Total retained records:** **{total}** (`0` discarded)  ",
        f"**India-confirmed (explicit text evidence):** **{len(cohorts['India'])}/{total} ({cohort_summaries['India']['share_of_corpus_pct']}%)**  ",
        f"**Global/other (explicit non-India evidence):** **{len(cohorts['Global/other'])}/{total} ({cohort_summaries['Global/other']['share_of_corpus_pct']}%)**  ",
        f"**Unknown (insufficient reliable evidence):** **{len(cohorts['Unknown'])}/{total} ({cohort_summaries['Unknown']['share_of_corpus_pct']}%)**  ",
        f"**Reclassified from v1 ingestion regex:** {len(reclassified_changes)} record(s) ({len(india_to_unknown)} `India → Unknown` + {len(unknown_to_global)} `Unknown → Global/other`).",
        "",
        "> **Critical Interpretation Rule:** Because the majority of records have `Unknown` geography, this corpus **cannot reliably establish Indian user behaviour**. A small subset of explicitly India-confirmed feedback suggests demand for clearer settlement closure and payment handoff. Further India-specific research is required. Global/other and Unknown records are preserved as product-UX comparison evidence, **never** presented as Indian user behavior.",
        "",
        "## Why Earlier Notes Said `29` India Markers vs `26` Confirmed Here (`v1` → `v2.0-strict`)",
        f"Earlier `v1` ingestion regex counted **{len(cohorts['India']) + len(india_to_unknown)}/{total}** India markers because it matched standalone `GPay` / `Google Pay`, which operates globally. `v2.0-strict` moved those **{len(india_to_unknown)}** records to `Unknown`:",
        "",
        *[f"- **`{c['id']}`** (`{c['old_country']} → {c['new_country']}`): `{c['evidence']}`" for c in india_to_unknown],
        "",
        f"The remaining **{len(unknown_to_global)}** reclassifications moved explicit non-India cues (`$`, `€`, `£`, `USD`, `UK`, `Venmo`, `Zelle`, etc.) from `Unknown → Global/other` (`{len(india_to_unknown)} + {len(unknown_to_global)} = {len(reclassified_changes)}` total).",
        "",
        "## Side-by-Side Theme Distribution Across Cohorts",
        "| Theme | India-confirmed (n=" + str(len(cohorts["India"])) + ") | Global/other (n=" + str(len(cohorts["Global/other"])) + ") | Unknown (n=" + str(len(cohorts["Unknown"])) + ") |",
        "|---|---:|---:|---:|",
    ]
    in_map = {t["theme_key"]: t for t in cohort_summaries["India"]["top_themes"]}
    gl_map = {t["theme_key"]: t for t in cohort_summaries["Global/other"]["top_themes"]}
    un_map = {t["theme_key"]: t for t in cohort_summaries["Unknown"]["top_themes"]}
    for tk in all_themes:
        lbl = theme_labels.get(tk, tk)
        md_lines.append(
            f"| {lbl} | {in_map[tk]['unique_ids']}/{len(cohorts['India'])} ({in_map[tk]['pct']}%) | "
            f"{gl_map[tk]['unique_ids']}/{len(cohorts['Global/other'])} ({gl_map[tk]['pct']}%) | "
            f"{un_map[tk]['unique_ids']}/{len(cohorts['Unknown'])} ({un_map[tk]['pct']}%) |"
        )
    OUT_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(
        f"GEO REPORT (v2.0-strict, total={total}, discarded=0): "
        f"India={len(cohorts['India'])} ({cohort_summaries['India']['share_of_corpus_pct']}%) | "
        f"Global/other={len(cohorts['Global/other'])} ({cohort_summaries['Global/other']['share_of_corpus_pct']}%) | "
        f"Unknown={len(cohorts['Unknown'])} ({cohort_summaries['Unknown']['share_of_corpus_pct']}%)"
    )
    print(f"Reclassified from v1 ingestion: {len(reclassified_changes)}")
    for ch in reclassified_changes[:12]:
        print(f"  - {ch['id']}: {ch['old_country']} -> {ch['new_country']} ({ch['evidence']})")


if __name__ == "__main__":
    main()
