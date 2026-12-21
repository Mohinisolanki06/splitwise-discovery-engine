"""Save a compliant search-indexed summary of Reddit themes (clearly marked NOT verbatim quotes)."""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import write_raw_csv, append_collection_note

today = dt.date.today().isoformat()
OUT = Path(__file__).resolve().parent.parent / "data" / "raw" / "reddit_search_synthesis_notes.csv"
LOG = Path(__file__).resolve().parent.parent / "data" / "raw" / "collection_log.txt"

# IMPORTANT: These are secondary search-engine synthesis notes across indexed public Reddit
# threads, NOT verbatim individual user reviews. They are kept in a separate file from
# verbatim review CSVs so they never inflate raw unique-record counts or golden-set metrics.
notes = [
    ("RDS001", "r/india; r/gurgaon; r/Chennai; r/Kochi | flatmates",
     "Flatmates report stalling when asked to settle accumulated balances (Rs 20k-60k), saying they still have expenses left to add before settling. One person often ends up acting as default banker for groceries (Blinkit/Zepto), utilities, and rent shortfalls.",
     "India", "Indexed Indian city subreddits (search summary, not verbatim)"),
    ("RDS002", "r/bangalore; r/mumbai; r/delhi | trips",
     "Trip groups split into three workflows: designated single paymaster with credit card/UPI + end-of-trip lump sum (sometimes waiting for salary day), upfront pooled cash/UPI fund, or real-time Splitwise/GPay logging.",
     "India", "Indexed Indian city subreddits (search summary, not verbatim)"),
    ("RDS003", "r/india; r/AskIndia; r/gurgaon | social_awkwardness",
     "Indian users report hesitation asking friends or hostel mates for small amounts (e.g., Rs 500-1000) to avoid sounding cheap/petty. Common workaround: framing requests around manufactured personal urgency or deducting owed amounts from next month's rent.",
     "India", "Indexed Indian subreddits (search summary, not verbatim)"),
    ("RDS004", "r/developersIndia; r/IndiaTech | alternatives",
     "Frustration with Splitwise free-tier daily expense limits drives users to Splitkaro, Google Pay/PhonePe split groups, Tricount, Excel/Sheets, WhatsApp bots, or DIY web apps. Users note UPI groups handle quick one-offs but lack long-term tracking and debt simplification.",
     "India", "Indexed Indian tech subreddits (search summary, not verbatim)"),
    ("RDS005", "r/mumbai; r/india | fairness",
     "Group dinner disputes over equal splits vs veg/non-veg or alcohol/non-drinker consumption create tension and delay agreement on amounts owed.",
     "India", "Indexed Indian city subreddits (search summary, not verbatim)"),
    ("RDS006", "r/personalfinanceindia; r/TwoXIndia | couples",
     "Dating/live-in couples use Splitwise (50:50 or income-proportional), while many married couples find running Splitwise tabs overly transactional and switch to joint pooled accounts or shared Google Sheets/Notion trackers.",
     "India", "Indexed Indian personal finance/lifestyle subreddits (search summary, not verbatim)"),
    ("RDS007", "r/bangalore; r/mumbai | flatmates_assets",
     "Confusion over big one-time shared assets (fridge, washing machine, security deposits) when flatmates move in/out at different times; complicates monthly settlement.",
     "India", "Indexed Indian city subreddits (search summary, not verbatim)"),
    ("RDS008", "r/personalfinance; r/ynab; r/askmath | simplify_debts",
     "Users report confusion when Simplify Debts redirects who pays whom (A owes C directly instead of A paying B), and when retroactive edits to old receipts silently shift balances. Also note cash-payment recording vs adding an expense breaks math.",
     "Unknown", "Indexed global subreddits (search summary, not verbatim)"),
    ("RDS009", "r/ynab; r/personalfinance | partial_and_external",
     "Users ignore Splitwise Pay due to friction/fees and settle externally via Venmo/PayPal/GPay/cash, then manually log 'Record a cash payment'. Partial payments require overriding the default full balance manually. Close pairs sometimes never formally settle and alternate paying.",
     "Unknown", "Indexed global subreddits (search summary, not verbatim)"),
]

rows = [
    {
        "feedback_id": fid,
        "source": "Reddit (Search Index Note)",
        "source_detail": detail,
        "date": "unknown",
        "collection_date": today,
        "title": "Public Reddit search-index theme note (non-verbatim)",
        "review_text": text,
        "rating": "",
        "app_version": "",
        "country": geo,
        "geography_evidence": ev,
        "language": "en",
        "public_url": "https://www.reddit.com/search/?q=splitwise+india",
        "collection_method": "web_search_index_summary",
    }
    for fid, detail, text, geo, ev in notes
]

n = write_raw_csv(OUT, rows)
msg = f"[{today}] Reddit direct JSON=403, RSS=429 (respected, not bypassed); saved {n} non-verbatim search-index notes separately in {OUT.name} + manual template reddit_manual_import_template.csv"
print(msg)
append_collection_note(LOG, msg)
