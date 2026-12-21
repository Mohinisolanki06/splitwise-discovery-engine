# Splitwise AI Discovery Engine

Public user feedback discovery & opportunity intelligence engine for the Splitwise Growth PM Graduation Project.

**Objective:** Identify, quantify, validate, and prioritize user problems that may prevent Indian Splitwise users from fully settling shared expenses within 7 days.

## Folder Structure
- `data/raw/` — Raw, anonymized public feedback per source (gitignored; contains no usernames, phone numbers, UPI IDs, or bank details)
- `data/cleaned/` — Deduplicated, PII-redacted, normalized records
- `data/validated/` — Records tagged with relevance, geography, and AI extractions
- `src/` — Collection, cleaning, classification, extraction, clustering, prioritization, and evaluation scripts
- `prompts/` — Versioned LLM system prompts
- `evaluation/` — Human-labelled golden set, evaluation results, and correction log
- `outputs/` — Aggregated theme, problem, and opportunity reports
- `docs/` — Architecture, data dictionary, and limitations

## Privacy & Compliance Rules
- Only public, permitted sources (no logged-in scraping or private communities).
- Usernames/handles/emails/phone numbers/UPI IDs are stripped at ingestion and never stored.
- Geography is marked `India` only when reliably evidenced (otherwise `Global/other` or `Unknown`).
