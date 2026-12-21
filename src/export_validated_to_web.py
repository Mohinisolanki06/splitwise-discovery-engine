"""Export cleaning report, curated extractions, golden set, v1-vs-v2 evaluation, claim verification & 9-Q summary into web/src/data/validated_evidence.json."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLEAN_REPORT = ROOT / "data" / "cleaned" / "cleaning_report.json"
CURATED_JSON = ROOT / "data" / "validated" / "curated_ai_extraction.json"
GROQ_V2_CSV = ROOT / "data" / "validated" / "groq_extracted_v2.csv"
EVAL_JSON = ROOT / "evaluation" / "evaluation_results.json"
GOLDEN_CSV = ROOT / "evaluation" / "golden_set.csv"
CLAIM_CSV = ROOT / "evaluation" / "claim_verification.csv"
CORR_CSV = ROOT / "evaluation" / "correction_log.csv"
Q9_MD = ROOT / "outputs" / "discovery_9_questions.md"
EVIDENCE_LOG_MD = ROOT / "docs" / "ai_evidence_log.md"
OUT_JSON = ROOT / "web" / "src" / "data" / "validated_evidence.json"


def load_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return list(csv.DictReader(path.open("r", encoding="utf-8", newline="")))


def main() -> None:
    cleaning = json.loads(CLEAN_REPORT.read_text(encoding="utf-8"))
    curated = json.loads(CURATED_JSON.read_text(encoding="utf-8"))
    evaluation = json.loads(EVAL_JSON.read_text(encoding="utf-8"))
    golden = load_csv(GOLDEN_CSV)
    corrections = load_csv(CORR_CSV)
    groq_v2 = load_csv(GROQ_V2_CSV)
    claim_verification = load_csv(CLAIM_CSV)
    q9_text = Q9_MD.read_text(encoding="utf-8")
    evidence_log_md = EVIDENCE_LOG_MD.read_text(encoding="utf-8") if EVIDENCE_LOG_MD.exists() else ""

    payload = {
        "cleaning_report": cleaning,
        "curated_count": len(curated),
        "curated_extractions": curated,
        "groq_v2_extractions": groq_v2,
        "claim_verification": claim_verification,
        "evaluation": evaluation,
        "golden_set": golden,
        "corrections": corrections,
        "discovery_9_questions_md": q9_text,
        "ai_evidence_log_md": evidence_log_md,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Exported validated evidence bundle -> {OUT_JSON} ({OUT_JSON.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
