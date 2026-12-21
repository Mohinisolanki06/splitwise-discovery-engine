"""Common schema and privacy-safe CSV utilities for raw public feedback."""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Iterable

RAW_COLUMNS = [
    "feedback_id",
    "source",
    "source_detail",
    "date",
    "collection_date",
    "title",
    "review_text",
    "rating",
    "app_version",
    "country",
    "geography_evidence",
    "language",
    "public_url",
    "collection_method",
]

# Basic PII patterns stripped at ingestion so no personal contact/payment data enters raw CSVs.
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_UPI_RE = re.compile(
    r"\b[A-Za-z0-9._-]{2,}@(?:okaxis|okhdfcbank|okicici|oksbi|ybl|ibl|axl|paytm|upi|apl|fbl|idfcbank|barodampay|kotak|jupiteraxis|sliceaxis|naviaxis)\b",
    re.IGNORECASE,
)
_PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")
_LONG_DIGIT_RE = re.compile(r"(?<!\d)\d{11,18}(?!\d)")


def strip_obvious_pii(text: str) -> str:
    """Remove emails, UPI handles, phone numbers, and long account-like digit strings."""
    if not text:
        return ""
    cleaned = _UPI_RE.sub("[REDACTED_UPI]", text)
    cleaned = _EMAIL_RE.sub("[REDACTED_EMAIL]", cleaned)
    cleaned = _PHONE_RE.sub("[REDACTED_PHONE]", cleaned)
    cleaned = _LONG_DIGIT_RE.sub("[REDACTED_NUMBER]", cleaned)
    return " ".join(cleaned.split()).strip()


def write_raw_csv(path: Path, rows: Iterable[dict]) -> int:
    """Write rows conforming to RAW_COLUMNS as UTF-8 CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RAW_COLUMNS)
        writer.writeheader()
        for row in rows:
            normalized = {col: row.get(col, "") for col in RAW_COLUMNS}
            normalized["title"] = strip_obvious_pii(str(normalized["title"]))
            normalized["review_text"] = strip_obvious_pii(str(normalized["review_text"]))
            writer.writerow(normalized)
            count += 1
    return count


def append_collection_note(log_path: Path, line: str) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(line.rstrip() + "\n")
