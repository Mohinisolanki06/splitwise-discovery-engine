"""Inspect near-duplicates and export high-signal records for structured analysis."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "cleaned" / "cleaned_feedback.csv"
DASH = ROOT / "web" / "src" / "data" / "dashboard_data.json"
OUT_TXT = ROOT / "data" / "validated" / "_high_signal_review_dump.txt"


def toks(t: str) -> set[str]:
    return {w for w in re.sub(r"[^a-z0-9\s]", " ", t.lower()).split() if len(w) >= 3}


def main() -> None:
    with CLEAN.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    sig = [(r["feedback_id"], toks(r["title"] + " " + r["review_text_clean"]), r["review_text_clean"]) for r in rows]
    pairs = []
    for i in range(len(sig)):
        t1 = sig[i][1]
        if len(t1) < 5:
            continue
        for j in range(i + 1, len(sig)):
            t2 = sig[j][1]
            if len(t2) < 5 or abs(len(t1) - len(t2)) > max(3, int(0.4 * len(t1))):
                continue
            inter = len(t1 & t2)
            if inter == 0:
                continue
            jac = inter / len(t1 | t2)
            if jac >= 0.72:
                pairs.append((round(jac, 2), sig[i][0], sig[j][0], sig[i][2][:65], sig[j][2][:65]))

    print(f"Near-dup pairs (Jaccard >= 0.72): {len(pairs)}")
    for p in pairs[:15]:
        print(" ", p)

    dash = json.loads(DASH.read_text(encoding="utf-8"))
    recs = dash["records"]

    # High-signal slices for careful structured extraction & 9-question synthesis
    india = [r for r in recs if r["country"] == "India"]
    rel_settle = [r for r in recs if r["relevance"] == "relevant"]
    fast_smooth = [r for r in recs if r["mentions_fast_or_smooth"]]
    pay_rec = [r for r in recs if "payment_recording" in r["themes"] or "settlement_responsibility" in r["themes"] or "trust_accuracy" in r["themes"] or "balance_clarity" in r["themes"]]

    lines = []
    def add_section(name: str, items: list[dict], limit: int = 80):
        lines.append(f"\n=== {name} (showing {min(len(items), limit)} of {len(items)}) ===")
        for r in items[:limit]:
            t = (r["title"] + " :: " if r["title"] else "") + r["text"].replace("\n", " ")
            lines.append(f"[{r['id']}] {r['source']} | {r['date']} | r={r['rating']} | c={r['country']} | theme={r['primary_theme']} | seg={','.join(r['segments'])}\n  TEXT: {t[:420]}")

    add_section("EXPLICIT INDIA RECORDS", india, 35)
    add_section("RESPONSIBILITY / TRUST / BALANCE / PAYMENT_RECORDING", pay_rec, 80)
    add_section("FAST / SMOOTH / POSITIVE COUNTER-EVIDENCE", fast_smooth, 25)
    add_section("COORDINATION & EXPENSE SPLITTING (SAMPLE)", [r for r in rel_settle if r["primary_theme"] in {"coordination", "expense_splitting", "financial_availability"}], 60)

    OUT_TXT.parent.mkdir(parents=True, exist_ok=True)
    OUT_TXT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote high-signal dump: {OUT_TXT} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
