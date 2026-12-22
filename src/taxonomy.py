"""Shared Theme Taxonomy v2.0, Geography Classifier v2.0, and Unsupported-Inference metrics."""

from __future__ import annotations

import re
from typing import Literal

TAXONOMY_VERSION = "2.0"
PROMPT_VERSION = "v2.0"
DATASET_VERSION = "raw-982-cleaned-v1"
GOLDEN_SET_VERSION = "golden-20-frozen-v1"

ALLOWED_THEMES = (
    "settlement_responsibility",
    "balance_clarity",
    "trust_accuracy",
    "payment_recording",
    "coordination",
    "expense_splitting",
    "usability",
    "payment_friction",
    "financial_availability",
    "paywall_limits",
    "other",
    "insufficient_evidence",
)

ALLOWED_GEOGRAPHIES = ("India", "Global/other", "Unknown")

CLAIM_SUPPORT_LABELS = (
    "supported",
    "partially_supported",
    "unsupported",
    "unable_to_determine",
)

# Direct, non-linguistic, non-name evidence ONLY for India
_INDIA_STRONG_RE = re.compile(
    r"(?:\b(?:india|indian|inr|rs\.?|rupees?|upi|phone\s?pe|paytm|bhim|neft|imps|"
    r"blinkit|zepto|swiggy|zomato|khatabook|"
    r"bengaluru|bangalore|mumbai|delhi|hyderabad|pune|chennai|kolkata|noida|gurgaon|gurugram|"
    r"goa|jaipur|ahmedabad|kochi|chandigarh|indore|lucknow|lakhs?|crores?)\b|₹)",
    re.IGNORECASE,
)

# Global / non-India direct evidence ONLY
_GLOBAL_STRONG_RE = re.compile(
    r"(?:\b(?:usd|eur|gbp|aud|cad|venmo|zelle|cash\s?app|monzo|ec\s+karte|"
    r"usa|u\.s\.a\.?|united\s+states|uk|u\.k\.|canada|australia|germany|europe|"
    r"dollars?|pounds?|euros?|london|new\s?york|toronto|sydney|frankfurt)\b|[$£€])",
    re.IGNORECASE,
)

# Ambiguous platforms operating both in India and globally
_AMBIGUOUS_GLOBAL_PAY_RE = re.compile(r"\b(?:gpay|google\s?pay|paypal|revolut|credit\s+card)\b", re.IGNORECASE)


def classify_geography_strict(text: str) -> tuple[Literal["India", "Global/other", "Unknown"], str]:
    """Deterministic geography check using ONLY reliable direct evidence.

    Rules strictly enforced:
    - Never infer from person names.
    - Never infer from English, Hindi, Hinglish, or other language/slang alone.
    - Never infer from app availability or storefront.
    - Treat standalone GPay/Google Pay as Unknown unless paired with a strong India cue.
    """
    if not text or not text.strip():
        return "Unknown", "none"

    in_m = _INDIA_STRONG_RE.search(text)
    gl_m = _GLOBAL_STRONG_RE.search(text)

    if in_m and gl_m:
        return "Unknown", f"conflicting_signals: india='{in_m.group(0)}' & global='{gl_m.group(0)}'"
    if in_m:
        return "India", f"explicit_india_evidence: '{in_m.group(0)}'"
    if gl_m:
        return "Global/other", f"explicit_global_evidence: '{gl_m.group(0)}'"

    amb_m = _AMBIGUOUS_GLOBAL_PAY_RE.search(text)
    if amb_m:
        return "Unknown", f"ambiguous_multi_country_platform: '{amb_m.group(0)}'"

    return "Unknown", "none"


def normalize_theme(raw_theme: str | None) -> str:
    """Map unknown/empty/ambiguous labels safely without forcing a settlement theme."""
    if not raw_theme or not raw_theme.strip():
        return "insufficient_evidence"
    key = raw_theme.strip().lower().replace("-", "_").replace(" ", "_")
    return key if key in ALLOWED_THEMES else "other"


def check_quote_fidelity(quote: str, source_text: str) -> bool:
    """True only when quote is ONE continuous verbatim substring (no '...' stitching)."""
    if not quote or not source_text:
        return False
    if "..." in quote or "…" in quote:
        return False
    norm_q = " ".join(quote.lower().split()).strip(" .\"'“”‘’")
    norm_s = " ".join(source_text.lower().split())
    return len(norm_q) >= 6 and norm_q in norm_s


def compute_unsupported_inference_metrics(reviews: list[dict]) -> dict:
    """Compute claim-support metrics from claim_verification.csv with explicit provenance.

    Formula:
      Unsupported inference rate = unsupported / total_evaluated * 100
      Partially supported rate   = partially_supported / total_evaluated * 100

    Returns status='Not evaluated' (NEVER 0.0!) when no claim reviews exist.
    Distinguishes agent-assisted reviews from independent human reviews so an
    agent-assisted pass is never mislabelled as a completed human audit.
    """
    valid_rows = [
        r for r in reviews
        if str(r.get("support_label", "")).strip().lower() in CLAIM_SUPPORT_LABELS
    ]
    valid_labels = [str(r.get("support_label", "")).strip().lower() for r in valid_rows]
    total = len(valid_labels)
    if total == 0:
        return {
            "status": "Not evaluated",
            "review_provenance": "none",
            "independent_human_review_status": "pending",
            "audit_status_label": "Not evaluated",
            "total_evaluated": 0,
            "supported": 0,
            "partially_supported": 0,
            "unsupported": 0,
            "unable_to_determine": 0,
            "agent_assisted_count": 0,
            "independent_human_count": 0,
            "unsupported_inference_rate": None,
            "partially_supported_rate": None,
        }

    agent_assisted_count = sum(
        1 for r in valid_rows
        if "[agent-assisted" in str(r.get("reviewer_note", "")).lower()
    )
    independent_human_count = total - agent_assisted_count

    if agent_assisted_count == total:
        provenance = "agent_assisted"
        human_status = "pending"
        status_label = "Agent-assisted review completed; independent human review pending"
    elif agent_assisted_count > 0:
        provenance = "mixed"
        human_status = "pending"
        status_label = f"Mixed review ({agent_assisted_count} agent-assisted, {independent_human_count} human); independent human review pending"
    else:
        provenance = "human"
        human_status = "completed"
        status_label = "Independent human review completed"

    supported = sum(1 for x in valid_labels if x == "supported")
    partial = sum(1 for x in valid_labels if x == "partially_supported")
    unsupported = sum(1 for x in valid_labels if x == "unsupported")
    unable = sum(1 for x in valid_labels if x == "unable_to_determine")

    return {
        "status": "Evaluated",
        "review_provenance": provenance,
        "independent_human_review_status": human_status,
        "audit_status_label": status_label,
        "total_evaluated": total,
        "supported": supported,
        "partially_supported": partial,
        "unsupported": unsupported,
        "unable_to_determine": unable,
        "agent_assisted_count": agent_assisted_count,
        "independent_human_count": independent_human_count,
        "unsupported_inference_rate": round(unsupported / total, 4),
        "partially_supported_rate": round(partial / total, 4),
    }


def compute_confusion_matrix(y_true: list[str], y_pred: list[str], labels: tuple[str, ...] | list[str]) -> dict[str, dict[str, int]]:
    """Build a dense square confusion matrix dictionary (rows=true, cols=pred)."""
    matrix: dict[str, dict[str, int]] = {
        t: {p: 0 for p in labels} for t in labels
    }
    for t, p in zip(y_true, y_pred):
        row = matrix.setdefault(t, {lbl: 0 for lbl in labels})
        row[p] = row.get(p, 0) + 1
    return matrix
