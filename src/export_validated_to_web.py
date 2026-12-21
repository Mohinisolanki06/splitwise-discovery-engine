"""Export cleaning report, curated extractions, golden-set evaluation, corrections & 9-Q summary into web/src/data/validated_evidence.json."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLEAN_REPORT = ROOT / "data" / "cleaned" / "cleaning_report.json"
CURATED_JSON = ROOT / "data" / "validated" / "curated_ai_extraction.json"
EVAL_JSON = ROOT / "evaluation" / "evaluation_results.json"
GOLDEN_CSV = ROOT / "evaluation" / "golden_set.csv"
CORR_CSV = ROOT / "evaluation" / "correction_log.csv"
Q9_MD = ROOT / "outputs" / "discovery_9_questions.md"
OUT_JSON = ROOT / "web" / "src" / "data" / "validated_evidence.json"


def main() -> None:
    cleaning = json.loads(CLEAN_REPORT.read_text(encoding="utf-8"))
    curated = json.loads(CURATED_JSON.read_text(encoding="utf-8"))
    evaluation = json.loads(EVAL_JSON.read_text(encoding="utf-8"))
    golden = list(csv.DictReader(GOLDEN_CSV.open("r", encoding="utf-8", newline="")))
    corrections = list(csv.DictReader(CORR_CSV.open("r", encoding="utf-8", newline="")))
    q9_text = Q9_MD.read_text(encoding="utf-8")

    payload = {
        "cleaning_report": cleaning,
        "curated_count": len(curated),
        "curated_extractions": curated,
        "evaluation": evaluation,
        "golden_set": golden,
        "corrections": corrections,
        "discovery_9_questions_md": q9_text,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Exported validated evidence bundle -> {OUT_JSON} ({OUT_JSON.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
