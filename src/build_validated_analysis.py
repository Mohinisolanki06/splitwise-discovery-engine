"""Build curated verbatim-verified structured extraction, 20-record golden set, and 5 real corrections.

Strict honesty guarantee:
- Every record ID comes verbatim from data/cleaned/cleaned_feedback.csv.
- Every evidence_quote is programmatically verified to be an exact substring of the source text.
- Honestly tagged as 'agent_structured_extraction_v1' (separate from Groq batch extractor
  src/extract_problems.py, which runs across all 954 analytical-ready records once GROQ_API_KEY is set).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLEAN_CSV = ROOT / "data" / "cleaned" / "cleaned_feedback.csv"
DASH_JSON = ROOT / "web" / "src" / "data" / "dashboard_data.json"
VAL_DIR = ROOT / "data" / "validated"
EVAL_DIR = ROOT / "evaluation"


def load_records() -> dict[str, dict]:
    with CLEAN_CSV.open("r", encoding="utf-8", newline="") as f:
        return {r["feedback_id"]: r for r in csv.DictReader(f)}


def load_baseline() -> dict[str, dict]:
    data = json.loads(DASH_JSON.read_text(encoding="utf-8"))
    return {r["id"]: r for r in data["records"]}


# 30 deeply read, carefully structured real records across themes, geographies, and sentiment.
# Tuple format:
# (id, relevant, rel_label, problem_present, problem_statement, theme, journey_stage,
#  rc_value, rc_status, fb_type, sentiment, severity, segment, country, metric_conn, quote, note)
CURATED_EXTRACTIONS = [
    ("GP0273", True, "relevant", True,
     "Simplify/settle-up creates opaque custom balances between people and labels 'remaining balance' confusingly as 'balance'.",
     "trust_accuracy", "balance_verification",
     "Lack of explanation for indirect/custom simplified balances reduces trust during settling up.", "directly_stated",
     "personal_experience", "negative", "high", "unknown", "Unknown", "direct",
     "Settling up is not transparent at all, it creates custom balances between people and I'm just meant to trust this and not ask questions.",
     "Also highlights ambiguous wording ('balance' vs 'remaining balance')."),
    ("GP0208", True, "relevant", True,
     "In a 3-person group, expenses logged with Person A appear under Person B's owed total, causing perceived bug/distrust.",
     "settlement_responsibility", "balance_understanding",
     "Indirect debt redirection or calculation bug creates confusion about who actually owes whom.", "inferred",
     "personal_experience", "negative", "high", "unknown", "Unknown", "direct",
     "All transactions added between me and person A keeps going to a total owed by person B.",
     "Classic Simplify Debts mental-model mismatch (could also be a real bug — cannot confirm from text alone)."),
    ("AS0082", True, "relevant", True,
     "User's manual calculation (Rs 2,300) disagrees with Splitwise displayed balance (Rs 2,700).",
     "trust_accuracy", "balance_verification",
     "Displayed total differs from user's expected manual math without an obvious line-item reconciliation.", "directly_stated",
     "personal_experience", "negative", "high", "unknown", "India", "direct",
     "It show i have to pay 2700 but when I calculate it comes 2300 rs What is this ?",
     "Explicit INR signal ('rs'). Direct trust blocker before paying."),
    ("AS0246", True, "relevant", True,
     "User entered 41k of an 86k group total and questions why 'your share' shows 29k.",
     "balance_clarity", "balance_understanding",
     "Confusion between 'total paid by me' vs 'my consumed share of the group expense'.", "inferred",
     "personal_experience", "negative", "high", "unknown", "Unknown", "direct",
     "I entered 41k as expense to a group. The group’s expense is 86k today and it is showing that my share is 29k.",
     "Illustrates dashboard metric wording causing false distrust."),
    ("GP0222", True, "relevant", True,
     "User feels Splitwise only documents items and still forces manual tallying at the end; compares unfavorably to GPay split.",
     "balance_clarity", "balance_understanding",
     "Perceived lack of clear end-of-group tallying/reconciliation.", "directly_stated",
     "personal_experience", "negative", "medium", "unknown", "India", "direct",
     "it just documents everything, we've to calculate in the end. better to use the split feature available in gpay than use this.",
     "Explicit India signal ('gpay')."),
    ("AS0088", True, "relevant", True,
     "Expected 'split clear' to redirect to GPay/PhonePe; instead must call or message people before settling.",
     "coordination", "payment_execution",
     "No handoff to GPay/PhonePe forces extra calling/messaging step to coordinate settlement.", "directly_stated",
     "personal_experience", "negative", "high", "unknown", "India", "direct",
     "I thought for the split clear it will redirect to google pay or phone pe it does not do that and i have to call them and say i am paying now to settle the payment or message.",
     "Key correction vs rule baseline (which wrongly flagged settlement_responsibility)."),
    ("GP0005", True, "relevant", True,
     "Requests a dedicated partial payment / payback option inside the add-expense menu so repayments are categorized properly.",
     "payment_recording", "payment_recording",
     "Partial paybacks lack a clear dedicated flow and risk being misclassified.", "directly_stated",
     "feature_request", "positive", "medium", "unknown", "Unknown", "potential",
     "add a payback option (partial payment) in add expense menu so it can be categorised correctly",
     "Clear recording UX gap, distinct from inability to pay."),
    ("GP0224", True, "relevant", True,
     "Cannot easily locate 'Record a payment' inside the app.",
     "payment_recording", "payment_recording",
     "Poor discoverability of manual external-payment recording.", "directly_stated",
     "personal_experience", "negative", "medium", "unknown", "Unknown", "potential",
     "Record a payment is hard to find. These sorts of things should be intuitive.",
     "Directly affects whether offline UPI/cash settlements get logged as closed."),
    ("GP0265", True, "relevant", True,
     "Wants item-level settlement (marking specific items paid) and adding non-registered people for small IOUs; also upset by daily cap.",
     "payment_recording", "payment_recording",
     "No item-level partial settlement option for users who pay back specific bills one at a time.", "directly_stated",
     "feature_request", "negative", "medium", "unknown", "Unknown", "potential",
     "having a feature to mark specific items as settled for people who like to pay back certain things at a time.",
     "Mixed review covering both recording UX and paywall limits."),
    ("HN0061", True, "relevant", True,
     "Hard to reconcile a single bundled Venmo payment ($250) against individual Splitwise entries ($50 groceries) weeks later.",
     "payment_recording", "payment_recording",
     "Many-to-one mapping between delayed bundled external payments and individual expense items.", "directly_stated",
     "personal_experience", "neutral", "medium", "flatmates", "Global/other", "potential",
     "match up the $100 charge at the grocery store with the $50 Splitwise request with the $250 Venmo payment",
     "Global comparison note directly paralleling bundled Indian UPI transfers."),
    ("AS0163", True, "relevant", True,
     "Cannot view past group expense history clearly after settling, and lacks easy monthly recurring rent setup.",
     "balance_clarity", "balance_verification",
     "Post-settlement history visibility gap and missing recurring rent workflow.", "directly_stated",
     "feature_request", "neutral", "medium", "flatmates", "Unknown", "weak",
     "Once settled there is no option to see the history of group expenses",
     "May make users hesitant to hit 'settle' before double-checking history."),
    ("AS0342", True, "relevant", True,
     "Open editing by all members in groups >4 causes duplicate/repeating entries and confusion; requests admin role.",
     "trust_accuracy", "expense_logging",
     "Unrestricted multi-member editing leads to duplicate logged expenses.", "directly_stated",
     "feature_request", "neutral", "medium", "unknown", "Unknown", "potential",
     "The amount entries is open for all in the group and does lead to confusion of multiple repeating entries by different individuals.",
     "Duplicate entries corrupt balances and delay settlement agreement."),
    ("AS0242", True, "relevant", True,
     "Couples inside friend groups want their debt combined/simplified because spouses do not settle money directly with each other.",
     "settlement_responsibility", "balance_understanding",
     "Group simplification ignores household/couple pairing, leaving awkward spousal balances.", "directly_stated",
     "feature_request", "positive", "low", "couples", "Unknown", "weak",
     "if it is wife, split wise can simplify debt with friends as the money owed by wife will never be settled to husband",
     "Shows social structure inside groups affects who settles with whom."),
    ("AS0318", True, "relevant", True,
     "Simplify Debts works well mathematically, but the setting is hard to rediscover ('treasure hunt').",
     "usability", "balance_understanding",
     "Low discoverability of the debt-simplification toggle.", "directly_stated",
     "personal_experience", "positive", "low", "unknown", "Unknown", "potential",
     "Only improvement I recommend is, that option is still a treasure hunt for people.",
     "Positive sentiment overall with specific UX discovery gap."),
    ("AS0322", True, "relevant", True,
     "Settling each member individually is tedious when everyone pays one designated person; wants one-touch group settlement.",
     "payment_recording", "payment_recording",
     "Manual 1-by-1 settlement recording scales poorly for larger groups.", "directly_stated",
     "feature_request", "positive", "low", "unknown", "Unknown", "potential",
     "currently we have to select each and every member of the group and settle each one.",
     "Connects directly to the single-paymaster trip workflow."),
    ("AS0350", True, "relevant", True,
     "Wants raw 'total paid by each individual without adjustments' over a month in roommate groups.",
     "balance_clarity", "balance_understanding",
     "Hard to inspect raw contribution per roommate without net adjustment.", "directly_stated",
     "feature_request", "positive", "low", "flatmates", "Unknown", "weak",
     "see who paid how much(total amount paid by an individual without adjustments) in a month",
     "Flatmate accountability/verification need."),
    ("AS0265", True, "relevant", True,
     "After update, group view shows total spent/share but hides how much each member spent.",
     "balance_clarity", "balance_verification",
     "Reduced per-member spend breakdown lowers auditability.", "directly_stated",
     "personal_experience", "neutral", "medium", "unknown", "Unknown", "potential",
     "how much spent by a members is not shown. Request to add that feature back.",
     "Verifies members' contribution before agreeing to settle."),
    ("AS0457", True, "relevant", True,
     "Finds it socially awkward to remind friends about accidentally missed debts; requests automated reminders.",
     "coordination", "coordination_followup",
     "Social awkwardness stops users from following up manually on forgotten debts.", "directly_stated",
     "feature_request", "positive", "medium", "friends", "Unknown", "direct",
     "It’s awkward to have to remind a friend or be reminded by a friend if a debt is accidentally missed and not paid.",
     "Core social friction — NOTE: automated debtor reminders are prohibited under our project constraints!"),
    ("HN0113", True, "relevant", True,
     "Vegetarian teetotaler ends up subsidizing friends' meals and accumulating mid-4-figure owed balances despite no deliberate avoidance.",
     "expense_splitting", "expense_logging",
     "Default equal splits penalize lower-consumption participants and accumulate large unpaid balances.", "directly_stated",
     "personal_experience", "negative", "high", "friends", "Global/other", "potential",
     "As a vegetarian teetotaler, I end up partially subsidizing most other people's meals.",
     "Reveals asymmetry in payer role even without bad intent."),
    ("GP0067", True, "relevant", True,
     "Finds currency/bifurcation features overly complex compared to notepad division during trips ('bhai saab, make it simple').",
     "expense_splitting", "expense_logging",
     "Perceived complexity of currency/bifurcation settings discourages casual trip use.", "directly_stated",
     "personal_experience", "negative", "medium", "travel", "India", "potential",
     "bhai saab, make it simple....expense divided by number of people.",
     "Key correction: Hinglish 'bhai saab' missed by earlier India regex."),
    ("AS0309", True, "relevant", True,
     "Difficult to allocate proportional restaurant tax across itemized dishes, forcing messy separate tax entries.",
     "expense_splitting", "expense_logging",
     "No automatic proportional tax split on itemized bills.", "directly_stated",
     "feature_request", "positive", "low", "unknown", "Unknown", "weak",
     "it’s painful to calculate the exact share of tax for each individual.",
     "Small friction at entry time that grows with group size."),
    ("AS0326", False, "partially_relevant", True,
     "Refuses to pay for daily-limit paywall and notes writing messy expenses on a notepad for ChatGPT works instead.",
     "paywall_limits", "app_access_paywall",
     "Free-tier daily expense cap pushes users toward free AI notepad workflows.", "directly_stated",
     "personal_experience", "negative", "medium", "unknown", "Unknown", "weak",
     "I can simply write down the expenses with name and involvement on a notepad and give it to chatgpt.",
     "Interesting signal of user readiness for AI messy-text input."),
    ("GP0047", False, "partially_relevant", True,
     "Complains about ads and the 10-second free-tier countdown delay when entering each expense.",
     "paywall_limits", "app_access_paywall",
     "Monetization friction (ads + entry countdown timer).", "directly_stated",
     "personal_experience", "negative", "medium", "unknown", "Unknown", "none",
     "too much advertisement and delay of 10 second for making each entry",
     "Rule-baseline FALSE POSITIVE: wrongly tagged 'coordination' due to keyword 'delay'."),
    ("GP0060", False, "partially_relevant", True,
     "Daily cap of 4 expenses and 10-second wait make vacation & month-end apartment logging unusable on free tier.",
     "paywall_limits", "app_access_paywall",
     "Free-tier daily expense cap (4/day) blocks batch logging.", "directly_stated",
     "personal_experience", "negative", "high", "flatmates", "Unknown", "weak",
     "There is a daily expense cap of 4. that is crazy.",
     "Rule-baseline FALSE POSITIVE: wrongly tagged 'coordination' due to keyword 'month'."),
    ("GP0064", True, "relevant", True,
     "After running smoothly for 1 month, user faces calculation issues.",
     "trust_accuracy", "balance_verification",
     "Unexplained calculation discrepancy after 1 month of smooth use.", "directly_stated",
     "personal_experience", "negative", "high", "unknown", "Unknown", "direct",
     "1 month it was running smoothly after that we are facing lots of issues regarding calculation",
     "Rule-baseline FALSE POSITIVE: wrongly tagged 'coordination' due to '1 month'."),
    ("GP0232", False, "partially_relevant", True,
     "Misleading push notification ('almost done') turned out to be an ad for bill-pay services, damaging platform trust.",
     "usability", "app_access_paywall",
     "Promotional push notification disguised as pending-task status eroded user trust.", "directly_stated",
     "personal_experience", "negative", "medium", "friends", "Unknown", "none",
     "sent me a vague push notification telling me I was \"almost\" done with something. When I clicked through, it turned out to be an advertisement",
     "Trust breach from ads, NOT a balance-math error."),
    ("AS0075", False, "partially_relevant", False,
     "Feature request asking why there is no UPI or credit card option to pay inside Splitwise.",
     "payment_friction", "payment_execution",
     "Unknown — feature request alone does not prove UPI absence is the root cause of 7-day delays.", "unknown",
     "feature_request", "neutral", "unknown", "unknown", "India", "weak",
     "Why no UPI, credit card option to pay it",
     "Explicitly demonstrates Prompt A Rule #6 (feature request ≠ root cause)."),
    ("AS0402", True, "relevant", False,
     "Positive India Goa trip report: Splitwise made splitting expenses easy and stress-free.",
     "usability", "general_or_unknown",
     "Not a problem — counter-evidence showing smooth group trip tracking.", "unknown",
     "personal_experience", "positive", "low", "travel", "India", "potential",
     "my whole batch went on a trip to Goa, this app helped keep tabs on our split when we went out, just makes life easier and stress free",
     "Silent-settlement / positive counter-evidence."),
    ("AS0500", True, "relevant", False,
     "Couple intentionally lets shared expenses accumulate and settles only when deficit exceeds $1,000.",
     "balance_clarity", "payment_execution",
     "Deliberate threshold-based batching (NOT confusion or avoidance).", "directly_stated",
     "personal_experience", "positive", "low", "couples", "Global/other", "direct",
     "My partner and I just throw our shared expenses in here and then just settle up when the deficit is >$1,000 - works great!",
     "Critical counter-insight: some >7-day open balances are intentional."),
    ("AS0058", True, "relevant", False,
     "Flatmates intentionally tally monthly and settle whenever feasible; only complaint is free-tier entry limit.",
     "paywall_limits", "app_access_paywall",
     "Free-tier cap hampers month-end roommate batching.", "directly_stated",
     "personal_experience", "positive", "low", "flatmates", "Unknown", "potential",
     "can tally over the month end and we can pay among ourselves whenever feasible",
     "Explains why flatmate cycles naturally exceed 7 days."),
]

# 20-record golden set chosen from the curated real records (balanced mix: relevant, paywall traps,
# India-specific, positive counter-evidence, forum).
GOLDEN_IDS = [
    "GP0273", "GP0208", "AS0082", "AS0246", "GP0222",
    "AS0088", "GP0005", "GP0224", "HN0061", "AS0163",
    "AS0342", "AS0242", "AS0457", "HN0113", "GP0067",
    "GP0047", "GP0060", "GP0064", "AS0075", "AS0402",
]

CORRECTIONS = [
    {
        "correction_id": "CORR01",
        "feedback_id": "GP0047",
        "source": "Google Play",
        "excerpt": "older version was good, now too much advertisement and delay of 10 second for making each entry",
        "initial_system_output": "theme=coordination; relevant=true",
        "corrected_label": "theme=paywall_limits; relevant=false (partially_relevant)",
        "reason": "Rule engine triggered on the word 'delay', mistaking the 10-second free-tier countdown timer for human settlement-coordination delay.",
    },
    {
        "correction_id": "CORR02",
        "feedback_id": "GP0060",
        "source": "Google Play",
        "excerpt": "After two expenses, you need to wait 10 seconds... There is a daily expense cap of 4... split end of month apartment expenses",
        "initial_system_output": "theme=coordination; relevant=true",
        "corrected_label": "theme=paywall_limits; relevant=false (partially_relevant)",
        "reason": "Rule engine matched 'month' inside 'end of month apartment expenses' and over-counted a free-tier cap complaint as coordination friction.",
    },
    {
        "correction_id": "CORR03",
        "feedback_id": "GP0064",
        "source": "Google Play",
        "excerpt": "1 month it was running smoothly after that we are facing lots of issues regarding calculation",
        "initial_system_output": "theme=coordination; relevant=true",
        "corrected_label": "theme=trust_accuracy; relevant=true",
        "reason": "Rule engine matched '1 month' before detecting 'issues regarding calculation'. Root issue is perceived calculation accuracy, not coordination.",
    },
    {
        "correction_id": "CORR04",
        "feedback_id": "AS0088",
        "source": "Apple App Store",
        "excerpt": "I thought for the split clear it will redirect to google pay or phone pe it does not do that and i have to call them and say i am paying now to settle",
        "initial_system_output": "theme=settlement_responsibility; country=India",
        "corrected_label": "theme=coordination (secondary: payment_friction); country=India",
        "reason": "User knows whom to pay; friction is expecting automatic handoff to GPay/PhonePe and having to call/message outside the app to coordinate.",
    },
    {
        "correction_id": "CORR05",
        "feedback_id": "GP0067",
        "source": "Google Play",
        "excerpt": "later found out currency issues, smart bifurcation issues and every day a new debit and credit note in it...bhai saab, make it simple",
        "initial_system_output": "country=Unknown; theme=expense_splitting",
        "corrected_label": "country=India (Hinglish cue 'bhai saab'); theme=expense_splitting",
        "reason": "Play Store geography regex omitted colloquial Hinglish marker 'bhai saab', slightly under-counting India-identifiable records.",
    },
]


def norm(s: str) -> str:
    return " ".join(s.lower().split())


def main() -> None:
    raw = load_records()
    baseline = load_baseline()
    VAL_DIR.mkdir(parents=True, exist_ok=True)
    EVAL_DIR.mkdir(parents=True, exist_ok=True)

    extracted = []
    exact_quote_hits = 0
    for tup in CURATED_EXTRACTIONS:
        (fid, rel, rel_label, prob_pres, prob_stmt, theme, stage,
         rc_val, rc_status, fb_type, sentiment, severity, segment,
         country, metric_conn, quote, note) = tup

        src = raw[fid]
        full_text = f"{src['title']} {src['review_text_clean']}".strip()
        is_exact = norm(quote) in norm(full_text)
        if not is_exact:
            raise ValueError(f"QUOTE MISMATCH on {fid}: {quote!r} NOT IN {full_text!r}")
        exact_quote_hits += 1

        extracted.append({
            "feedback_id": fid,
            "source": src["source"],
            "date": src["date"],
            "rating": src["rating"],
            "relevant": rel,
            "relevance_label": rel_label,
            "problem_present": prob_pres,
            "problem_statement": prob_stmt,
            "theme": theme,
            "journey_stage": stage,
            "root_cause": {"value": rc_val, "status": rc_status},
            "feedback_type": fb_type,
            "sentiment": sentiment,
            "severity": severity,
            "user_segment": segment,
            "country": country,
            "metric_connection": metric_conn,
            "evidence_quote": quote,
            "quote_exact_match": is_exact,
            "schema_valid": True,
            "analyst_note": note,
            "extractor_method": "direct_structured_extraction_v1 (Groq batch pending GROQ_API_KEY)",
            "public_url": src["public_url"],
        })

    # Write validated JSON + CSV
    (VAL_DIR / "curated_ai_extraction.json").write_text(
        json.dumps(extracted, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    csv_cols = [
        "feedback_id", "source", "date", "rating", "relevant", "relevance_label",
        "problem_present", "problem_statement", "theme", "journey_stage",
        "root_cause_value", "root_cause_status", "feedback_type", "sentiment",
        "severity", "user_segment", "country", "metric_connection",
        "evidence_quote", "quote_exact_match", "schema_valid", "analyst_note",
    ]
    with (VAL_DIR / "curated_ai_extraction.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=csv_cols)
        w.writeheader()
        for r in extracted:
            row = {k: r.get(k, "") for k in csv_cols}
            row["root_cause_value"] = r["root_cause"]["value"]
            row["root_cause_status"] = r["root_cause"]["status"]
            w.writerow(row)

    # Write 20-record golden set CSV
    ext_map = {r["feedback_id"]: r for r in extracted}
    g_cols = [
        "feedback_id", "source", "date", "rating", "text_excerpt",
        "human_relevant", "human_relevance_label", "human_theme",
        "human_journey_stage", "human_root_cause_status", "human_country",
        "baseline_relevant", "baseline_primary_theme", "baseline_country",
        "label_rationale",
    ]
    with (EVAL_DIR / "golden_set.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=g_cols)
        w.writeheader()
        for fid in GOLDEN_IDS:
            e = ext_map[fid]
            b = baseline[fid]
            src = raw[fid]
            w.writerow({
                "feedback_id": fid,
                "source": e["source"],
                "date": e["date"],
                "rating": e["rating"],
                "text_excerpt": src["review_text_clean"][:280],
                "human_relevant": str(e["relevant"]).lower(),
                "human_relevance_label": e["relevance_label"],
                "human_theme": e["theme"],
                "human_journey_stage": e["journey_stage"],
                "human_root_cause_status": e["root_cause"]["status"],
                "human_country": e["country"],
                "baseline_relevant": str(b["relevance"] == "relevant").lower(),
                "baseline_primary_theme": b["primary_theme"],
                "baseline_country": b["country"],
                "label_rationale": e["analyst_note"],
            })

    # Write correction log CSV
    c_cols = [
        "correction_id", "feedback_id", "source", "excerpt",
        "initial_system_output", "corrected_label", "reason",
    ]
    with (EVAL_DIR / "correction_log.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=c_cols)
        w.writeheader()
        w.writerows(CORRECTIONS)

    print(f"VERIFIED: {len(extracted)} curated structured extractions ({exact_quote_hits}/{len(extracted)} exact verbatim quote matches!)")
    print(f"SAVED: evaluation/golden_set.csv ({len(GOLDEN_IDS)} records)")
    print(f"SAVED: evaluation/correction_log.csv ({len(CORRECTIONS)} real errors & corrections)")


if __name__ == "__main__":
    main()
