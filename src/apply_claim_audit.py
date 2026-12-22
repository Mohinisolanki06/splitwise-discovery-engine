"""Write the rigorous 20-record claim-support audit (with exact provenance & quotes) to evaluation/claim_verification.csv."""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLAIM_CSV = ROOT / "evaluation" / "claim_verification.csv"

# Rigorous record-by-record audit against full original text in cleaned_feedback.csv.
# Provenance: agent-assisted claim audit requested by user (independent human spot-check recommended).
AUDIT_VERDICTS: dict[str, tuple[str, str]] = {
    "GP0005": (
        "supported",
        "[agent-assisted audit] Non-problem feature request accurately marked problem_present=false, rc=unknown; exact quote matches full text.",
    ),
    "GP0047": (
        "supported",
        "[agent-assisted audit] Problem, directly_stated cause (ads + 10s wait), and exact quote all match full text verbatim.",
    ),
    "GP0060": (
        "supported",
        "[agent-assisted audit] Daily cap of 4, 10s wait, unusable wording, and quote all directly match source text. Minor note: '(free-tier limit)' is inferred context.",
    ),
    "GP0064": (
        "supported",
        "[agent-assisted audit] Matches 'lots of issues regarding calculation' and properly labels 'calculation errors' as inferred; exact quote.",
    ),
    "GP0067": (
        "supported",
        "[agent-assisted audit] Problem & RC match full text ('smart bifurcation issues... remove your AI or smart allocation pls'). Note: quote_exact_match=False was a checker false-negative because the ORIGINAL review contains literal ellipses '...'; also geo=Unknown follows strict anti-language policy.",
    ),
    "GP0208": (
        "partially_supported",
        "[agent-assisted audit] User hedged ('I think there might be a bug in the system'), yet model marked RC='system bug' as directly_stated. Redirect could be Simplify Debts rather than a confirmed bug.",
    ),
    "GP0222": (
        "supported",
        "[agent-assisted audit] Problem matches verbatim; RC='incorrect tally calculation' is honestly marked inferred; exact quote. (Geo=Unknown follows ambiguous standalone GPay rule.)",
    ),
    "GP0224": (
        "supported",
        "[agent-assisted audit] Directly matches 'Record a payment is hard to find. These sorts of things should be intuitive'; RC properly marked inferred.",
    ),
    "GP0273": (
        "supported",
        "[agent-assisted audit] Problem statement and RC (misleading 'balance' label, missing reverse calculation, opaque custom balances) are all directly stated in the full review.",
    ),
    "AS0075": (
        "unsupported",
        "[agent-assisted audit] Bare 9-word feature question ('Why no UPI, credit card option to pay it') was over-claimed as problem_present=true, severity=high, sentiment=negative — contradicting Prompt v2.0 rule against treating bare requests as high-severity problems.",
    ),
    "AS0082": (
        "supported",
        "[agent-assisted audit] Problem (2700 vs 2300 rs mismatch) and rc=unknown match source accurately. Separate geo miss: country=Unknown missed lowercase 'rs'.",
    ),
    "AS0088": (
        "supported",
        "[agent-assisted audit] Problem (no GPay/PhonePe redirect forces call/message), RC, India geo ('phone pe'), and exact quote all match full text.",
    ),
    "AS0163": (
        "supported",
        "[agent-assisted audit] Both recurring rent and settled-history gaps match full text verbatim. Minor omission: RC mentions settled history only, not recurring rent.",
    ),
    "AS0242": (
        "partially_supported",
        "[agent-assisted audit] Playful feature suggestion ('wife... :)') was framed as problem_present=true rather than a non-problem feature request; RC phrasing is reasonable but marked inferred.",
    ),
    "AS0246": (
        "partially_supported",
        "[agent-assisted audit] Model echoes user's unverified assumption ('algorithm miscalculates share' / 'Wrong amount') when 41k paid vs 29k share on an 86k group total strongly resembles total-paid vs consumed-share confusion.",
    ),
    "AS0342": (
        "supported",
        "[agent-assisted audit] Problem (open editing causes duplicate entries), directly_stated RC, and exact quote all match full text accurately.",
    ),
    "AS0402": (
        "supported",
        "[agent-assisted audit] Positive Goa trip praise accurately marked problem_present=false, rc=unknown, country=India ('Goa'), exact quote.",
    ),
    "AS0457": (
        "supported",
        "[agent-assisted audit] Problem (awkwardness manually reminding friends without auto-reminders), directly_stated RC, and exact quote match source verbatim.",
    ),
    "HN0061": (
        "partially_supported",
        "[agent-assisted audit] Source calls the double-entry spreadsheet 'a little tedious' (not Splitwise directly) and does not claim Splitwise causes delayed Venmo payments; problem phrasing slightly overstates blame.",
    ),
    "HN0113": (
        "partially_supported",
        "[agent-assisted audit] Full text DOES end with 'small charges add up, and it doesn't always cancel out', but the chosen evidence_quote omits that sentence AND the claim omits the user's primary detail (vegetarian teetotaler subsidizing others' meals).",
    ),
}


def main() -> None:
    rows = list(csv.DictReader(CLAIM_CSV.open("r", encoding="utf-8", newline="")))
    for r in rows:
        fid = r["feedback_id"]
        if fid in AUDIT_VERDICTS:
            lbl, note = AUDIT_VERDICTS[fid]
            r["support_label"] = lbl
            r["reviewer_note"] = note

    fieldnames = list(rows[0].keys())
    with CLAIM_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    counts = Counter(r["support_label"] for r in rows)
    print(f"Updated {CLAIM_CSV}: {dict(counts)} (total={len(rows)})")


if __name__ == "__main__":
    main()
