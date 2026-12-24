# Synthesis: Answering the 9 Discovery Questions (Part 1)

**Dataset Basis:**
- **982 unique verbatim public records** (`Apple App Store`: 513, `Google Play`: 311, `Hacker News`: 158) after removing **107 exact cross-feed/storefront duplicates** (including 100/100 Play Store US/IN overlaps).
- Near-duplicate audit (`Jaccard >= 0.72`): **0 remaining near-duplicates**.
- **954 analytical-ready** records (`28` ultra-short low-info records flagged) — **`954 / 954` (`100.0%`) analysed by Groq LLM (`Prompt v2.0`, `groq_extracted_v3.csv`)** across 3 models stamped per row: `qwen/qwen3.8-27b` (`590`), `openai/gpt-oss-120b` (`360`), `openai/gpt-oss-20b` (`4`). Verbatim exact quotes: **`933/954` (`97.8%`)**; 30-record random spot-check (`seed=42`): **`29/30` (`96.7%`)**.
- **Noise vs. settlement signal (`n=954` LLM):** `paywall_limits` (`345`, `36.2%`) + `usability` (`323`, `33.9%`) = **`668/954` (`70.0%`)**. **In-scope settlement-journey themes (6 themes):** **`117/954` (`12.3%`)** (`154/954`, `16.1%` including `37` out-of-scope `payment_friction`).
- **30 deeply analysed, verbatim-verified structured extractions** (`100%` quote fidelity).
- **20-record frozen golden set (`golden-20-frozen-v1`, SHA-256 unchanged):** Baseline theme acc `45.0%` (macro-F1 `45.1%`) → Groq `v1.0` `50.0%` (macro-F1 `43.6%`, geo `65.0%`) → **Groq `v2.0` (`openai/gpt-oss-120b`): Theme Acc `70.0%`, Macro-P/R `75.9%`, Macro-F1 `72.2%`, Geo Acc `80.0%`, Quote Fidelity `95.0%`, binary Relevance F1 `97.0%` (NOT overall accuracy), Human Claim Audit Unsupported `0.0% (0/20)` / Partially Supported `20.0% (4/20)`**. *(Groq `v2.0` `qwen/qwen3.8-27b`, `590/954`: **Theme Acc `85.0%`, Macro-P `90.0%`, Macro-R `89.8%`, Macro-F1 `89.6%`, Geo Acc `90.0%`, Quote Fidelity `90.0%`, binary Relevance F1 `91.9%`** — see `docs/ai_evidence_log.md`.)*
- **Co-leading opportunity ranking (`outputs/opportunity_report.csv`, `n=954`):** **`OPP4` Payment recording gaps (`4.20/5`, `#1`, `28/954`)** and **`OPP1` Trust in balance accuracy (`4.05/5`, `#2`, `17/954`)** sit in a close dead heat (`0.15` gap; flips under `3/6` weight profiles & `5/61` OAT `±1` shifts), followed by **`OPP2` Balance clarity (`3.80/5`, `#3`, `24/954`)**. Initial hypothesis **`H6` (`OPP3`: `3.65/5`, `11/954`)** is `#4` and the smallest settlement theme.
- **Geography split (`v2.0-strict`, 0 discarded):** **`26/982 (2.6%)` India-confirmed** *(only **`3/26`** in in-scope settlement themes: `1` `payment_recording`, `1` `trust_accuracy`, `1` `expense_splitting`; `0` H6/balance clarity/coordination; `11` paywall, `8` payment_friction, `3` usability, `1` other)*, **`76/982 (7.7%)` Global/other**, **`880/982 (89.6%)` Unknown**. *(Earlier `v1` ingestion regex counted `29/982` India markers because it matched standalone `"GPay"`/`"Google Pay"`, which operates globally; `v2.0-strict` reclassified `GP0222`, `AS0061`, and `AS0085` to `Unknown`.)*
- *Separate non-verbatim context:* 9 indexed Reddit search-synthesis notes (direct Reddit JSON=403 / RSS=429 respected, excluded from counts).

> **Honesty Caveat:** Public posts over-represent vocal complaints (44.3% 1-star) and paywall anger (26.8%, 263/982; excluded from `coordination`, leaving `8/982`). Silent fast settlements leave minimal trace. Because **89.6% (`880/982`) have unknown geography** and only **2.6% (`26/982`) are India-confirmed**, this dataset **cannot reliably establish Indian user behaviour** on its own. Hypotheses below **must be validated in Part 3 India-specific primary interviews**.

---

### Q1. Why do people add shared expenses to an app, and what do they expect to happen next?
- **Primary motivations:** Avoid doing mental math during trips/flatshares, keep a neutral "audit trail" of who paid what, and avoid feeling like the person chasing cash.
  - `[AS0402]` (India, 5★): *"my whole batch went on a trip to Goa, this app helped keep tabs on our split when we went out, just makes life easier and stress free"*
  - `[HN0131]` (Flatmates): *"Splitwise has been an argument saver for dividing up rent... unless you're using some type of 'unbiased' tool."*
  - `[AS0377]` (India, 5★): *"transaction added in transaction ledger for audit purpose."*
- **Expected next step (tentative closure/handoff signal):** A small subset of explicitly India-confirmed feedback suggests demand for clearer settlement closure and payment handoff. Further India-specific research is required.
  - `[AS0088]` (India-confirmed — `"phone pe"`, 1★): *"I thought for the split clear it will redirect to google pay or phone pe it does not do that and i have to call them and say i am paying now to settle the payment or message."*
  - `[GP0222]` (Unknown under `v2.0-strict` — standalone `"gpay"`, 1★; *previously tagged India in `v1`*): *"it just documents everything, we've to calculate in the end. better to use the split feature available in gpay than use this."*

### Q2. What happens between an expense being added and it being settled?
- **Four distinct patterns emerge:**
  1. **Batch logging instead of real-time logging:** Users save receipts and log weekly, at month-end, or post-trip (`[AS0303]`: *"Most of us sharing a flat generally add expenses at end of week"*; `[GP0068]`: *"After a trip once transactions post is when I tally up and enter data"*). Free-tier caps (3–4/day) now break batching (`[GP0060]`).
  2. **Manual verification / confusion before paying:** Users double-check totals, question "your share" vs "net paid", or wonder why balances shifted (`[AS0082]`, `[AS0246]`, `[GP0208]`, `[GP0273]`).
  3. **Duplicate / messy entries in larger groups:** Open editing causes repeating entries (`[AS0342]`: *"does lead to confusion of multiple repeating entries by different individuals"*).
  4. **Coordination & external payment gap:** Switching out of Splitwise to call/message or pay via UPI/Venmo, then forgetting or struggling to match the bundled transfer back (`[AS0088]`, `[HN0061]`).
  - *Reddit context note (non-verbatim, `[RDS001]`):* Flatmates also stall by saying *"I still have expenses left to add"* before settling.

### Q3. What makes some expenses settle within days and others stay open for months?
- **Settles smoothly / quickly (counter-evidence):**
  - Clear group context (short trip with finite end date, `[AS0429]`: *"At the end of the trip, it makes it really easy to settle up by combining into the few as possible transactions"*).
  - Simplify Debts enabled and understood (`[AS0308]`, `[AS0349]`).
  - Small trusted circles where one person clears/tallies cleanly (`[AS0113]`, `[AS0355]`).
- **Stays open longer — TWO very different reasons (do NOT lump together!):**
  - **Intentional cycles (NOT failure!):** Couples settle only past a threshold (`[AS0500]`: *"settle up when the deficit is >$1,000 - works great!"*); flatmates batch monthly (`[AS0058]`: *"can tally over the month end and we can pay among ourselves whenever feasible"*); close coworkers/friends alternate picking up the next bill (`[HN0099]`, `[HN0069]`).
  - **Friction-driven delays (solvable opportunities!):** Balance distrust/calculation confusion (`[AS0082]`, `[AS0246]`, `[GP0208]`, `[GP0273]`), social awkwardness following up (`[AS0457]`), poor discoverability of partial/manual payment recording (`[GP0005]`, `[GP0224]`), and unlinked external transfers (`[HN0061]`).
- *Evidence gap:* Public posts rarely report exact days-to-settle (e.g., 3 days vs 14 days). Part 3 interviews must capture actual timelines.

### Q4. How do people settle in practice, and what do they do afterwards?
- **Settled outside the app** via UPI (GPay/PhonePe/Paytm), Venmo/PayPal, bank transfer, or cash — rarely through in-app transfers (`[AS0489]`: *"don't pay the person through the app, will take at least 5 days up to weeks to withdraw the funds"*).
- **After paying outside, recording breaks down:**
  - Users struggle to find `Record a payment` (`[GP0224]`).
  - Partial paybacks / item-specific repayments lack a clear dedicated flow (`[GP0005]`, `[GP0265]`).
  - Bundled external payments don't cleanly map back to specific line items (`[HN0061]`).
  - Some worry about losing visibility of settled expense history (`[AS0163]`: *"Once settled there is no option to see the history of group expenses"*).

### Q5. Who tends to pay first, who tends to settle last, and how do people describe their role?
- **Asymmetric payer role is real:** Default equal splits and convenience cause conscientious/lower-consumption participants to carry large balances (`[HN0113]`: *"As a vegetarian teetotaler, I end up partially subsidizing most other people's meals... I ended up being owed mid 4 figures on Splitwise... even though none of us makes an extra effort to avoid paying checks"*).
- **One designated paymaster / organizer** often collects from everyone (`[AS0322]`: *"all member give to one person only and that person can settle it for all"*), or asks for an admin role to prevent duplicate entries (`[AS0342]`).
- *Evidence gap:* Public reviews almost **never** come from "late payers" describing themselves — strong self-selection bias! Part 3 interviews **must** include late/slow settlers.

### Q6. What do people check, trust, or doubt about the balances they see?
- **Users actively doubt 4 specific things:**
  1. **Opacity of Simplify Debts / indirect redirects:** `[GP0273]` (*"it creates custom balances between people and I'm just meant to trust this and not ask questions"*), `[GP0208]` (*"All transactions added between me and person A keeps going to a total owed by person B"*).
  2. **Ambiguous labels ("your share" vs "total paid" vs "remaining balance"):** `[AS0246]`, `[GP0273]`, `[AS0265]` (*"how much spent by a members is not shown"*), `[AS0350]` (*"total amount paid by an individual without adjustments"*).
  3. **Manual math mismatch:** `[AS0082]` (*"It show i have to pay 2700 but when I calculate it comes 2300 rs What is this ?"*), `[GP0064]`.
  4. **Duplicate entries & misleading notifications:** `[AS0342]` (open editing), `[GP0232]` (ad disguised as status notification broke trust).

### Q7. What do people say to each other, outside the app, about money owed?
- **Public dataset limitation (honest gap):** App-store reviews rarely quote private WhatsApp/verbal messages! Only indirect clues appear:
  - Calling/messaging just to announce payment (`[AS0088]`: *"have to call them and say i am paying now to settle the payment or message"*).
  - Feeling awkward nudging friends (`[AS0457]`: *"It's awkward to have to remind a friend or be reminded by a friend"*).
  - Texting friends because app notifications were turned off due to spam (`[GP0051]`).
  - *Reddit context note (non-verbatim, `[RDS003]`, `[RDS001]`):* Framing requests around personal urgency to avoid sounding cheap, or flatmates stalling with *"mere expenses baaki hain"*.
- **Direct Part 3 priority:** Ask interviewees verbatim what they *actually* send on WhatsApp — and what they leave unsaid.

### Q8. How do patterns differ across group types, group size, and amounts?
| Segment | Full-Corpus LLM Count (`n=954`) | Observed Pattern (Where Explicitly Evidenced) | Evidence Strength |
|---|---:|---|---|
| **Travel / Trips** | **94** | Finite endpoint triggers settlement; batch entry post-trip; strong Simplify Debts appreciation (`[AS0349]`, `[AS0402]`, `[AS0429]`, `[GP0067]`, `[GP0068]`). | Moderate |
| **Friends** | **88** | High social awkwardness around reminders; unequal consumption friction (`[AS0457]`, `[HN0113]`). | Moderate |
| **Flatmates / Roommates** | **41** | Ongoing monthly/weekly batching; need raw spend per member, recurring rent, & clear post-settle history (`[AS0058]`, `[AS0163]`, `[AS0303]`, `[AS0350]`, `[HN0061]`). | Moderate |
| **Couples / Partners** | **12** | Often **intentionally** leave balances open until a threshold or skip settling inside mixed friend groups (`[AS0500]`, `[AS0242]`). | Low–Moderate (verbatim + Reddit notes) |
| **Family** | **8** | Shared household bills & occasional trips; minimal detail in public reviews. | Low |
| **Colleagues / Office** | **4** | Often rotate who pays next lunch rather than micro-settling (`[HN0099]`). | Low (only 4/954 hits!) |
| **Unknown segment** | **707** | Public reviewers rarely state group type (`23/26` India-confirmed records are `unknown`; `3` `friends`). | Not inferred |
| **Group Size > 4** | — | Duplicate entries become an issue (`[AS0342]`) & Simplify Debts toggle becomes hard to find (`[AS0318]`). | Low |
| **Amounts** | — | *Insufficient verbatim data* to quantify INR/USD thresholds cleanly (exceptions: `[AS0082]` Rs 2.7k, `[AS0246]` 41k/86k, `[AS0500]` $1k threshold). | Low — collect in Part 3 |

### Q9. What unmet needs emerge consistently across conversations?
1. **Plain-language balance audit & reconciliation ("Why do I owe X to Person Y?")** — explaining Simplify Debts redirection, total paid vs consumed share, and per-member breakdown (`[GP0273]`, `[GP0208]`, `[AS0246]`, `[AS0265]`, `[AS0350]`). *(High controllability under project constraints!)*
2. **Messy-input to clean split/reconciliation workflow** — note `[AS0326]` users are **already pasting messy expense notes into ChatGPT**!
3. **Frictionless external/partial/item-level payment recording & history** — clear payback/partial flow and retained settled history (`[GP0005]`, `[GP0224]`, `[GP0265]`, `[AS0163]`, `[HN0061]`).
4. **Low-awkwardness closure clarity** — knowing when everyone's done logging before settling (zero automated debtor nudges!).
5. *(Out of scope / restricted)* **Native UPI integration** (`[AS0075]`, `[AS0159]`, `[AS0370]`, `[AS0396]`) & **automated debtor reminders** (`[AS0026]`, `[AS0319]`, `[AS0403]`, `[AS0457]`) — frequent requests, **NOT controllable under project constraints**.
