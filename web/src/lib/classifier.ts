// Shared PII redaction + deterministic rule-based preview classifier (mirrors src/schema.py).

const UPI_RE =
  /\b[A-Za-z0-9._-]{2,}@(?:okaxis|okhdfcbank|okicici|oksbi|ybl|ibl|axl|paytm|upi|apl|fbl|idfcbank|barodampay|kotak|jupiteraxis|sliceaxis|naviaxis)\b/gi;
const EMAIL_RE = /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g;
const PHONE_RE = /(?<!\d)(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)/g;
const LONG_NUM_RE = /(?<!\d)\d{11,18}(?!\d)/g;

export function redactPII(input: string): { redacted: string; count: number } {
  let count = 0;
  const replaceCount = (str: string, re: RegExp, token: string) =>
    str.replace(re, () => {
      count += 1;
      return token;
    });

  let out = input;
  out = replaceCount(out, UPI_RE, "[REDACTED_UPI]");
  out = replaceCount(out, EMAIL_RE, "[REDACTED_EMAIL]");
  out = replaceCount(out, PHONE_RE, "[REDACTED_PHONE]");
  out = replaceCount(out, LONG_NUM_RE, "[REDACTED_NUMBER]");
  out = out.replace(/\s+/g, " ").trim();
  return { redacted: out, count };
}

export interface AnalysisOutput {
  mode: "groq_llm" | "rule_based_preview";
  model: string;
  redacted_text: string;
  pii_items_redacted: number;
  structured: {
    relevant: boolean;
    problem_present: boolean;
    problem_statement: string;
    theme: string;
    journey_stage: string;
    root_cause: { value: string; status: "directly_stated" | "inferred" | "unknown" };
    sentiment: "positive" | "neutral" | "negative";
    severity: "low" | "medium" | "high" | "unknown";
    user_segment: string;
    country: "India" | "Global/other" | "Unknown";
    metric_connection: "direct" | "potential" | "weak" | "none";
    evidence_quote: string;
    confidence: number;
  };
  note: string;
}

const RULES: Array<{ theme: string; stage: string; re: RegExp; problem: string }> = [
  {
    theme: "settlement_responsibility",
    stage: "balance_understanding",
    re: /\b(who\s+(?:to|should|do\s+i)\s+pay|who\s+owes\s+wh(?:o|om)|simplify\s+debts?|debt\s+simplif\w*|paying\s+someone\s+(?:i\s+didn|else)|middleman|redirect|confus.*who|unclear\s+who)\b/i,
    problem: "User is confused about who should pay whom or why debts were redirected.",
  },
  {
    theme: "financial_availability",
    stage: "payment_execution",
    re: /\b(can'?t\s+afford|no\s+money|broke|salary\s+day|paycheck|cash\s+crunch|tight\s+budget|wait\s+until\s+paid|short\s+on\s+cash)\b/i,
    problem: "User indicates temporary lack of funds rather than app confusion.",
  },
  {
    theme: "trust_accuracy",
    stage: "balance_verification",
    re: /\b(wrong\s+(?:balance|math|amount|calculation)|miscalculat|inaccurate|discrepanc|changed\s+without|double\s+(?:count|charge|entry)|fake\s+settle|clicked\s+settle|didn'?t\s+actually\s+pay|audit|trust)\b/i,
    problem: "User questions the accuracy or integrity of displayed balances/settlements.",
  },
  {
    theme: "balance_clarity",
    stage: "balance_understanding",
    re: /\b(tally|total\s+balance|net\s+balance|doesn'?t\s+add\s+up|hard\s+to\s+(?:understand|follow|track)|confus.*balance|calculate\s+in\s+the\s+end|summary|breakdown)\b/i,
    problem: "User struggles to reconcile or understand the overall net balance.",
  },
  {
    theme: "payment_recording",
    stage: "payment_recording",
    re: /\b(record\s+(?:a\s+)?(?:cash|payment)|mark\s+(?:as\s+)?paid|partial\s+payment|payback|undo\s+settle|accidentally\s+settled|logged\s+as\s+expense|forgot\s+to\s+record|settled?\s+outside)\b/i,
    problem: "Friction recording external, partial, or accidental settlement payments.",
  },
  {
    theme: "payment_friction",
    stage: "payment_execution",
    re: /\b(upi|gpay|google\s?pay|phonepe|paytm|venmo|zelle|paypal|direct\s+pay|in-?app\s+pay|payment\s+integration|credit\s+card\s+option)\b/i,
    problem: "User requests or notes lack of direct external payment rail integration (note: not automatically proof of delay cause).",
  },
  {
    theme: "coordination",
    stage: "coordination_followup",
    re: /\b(remind|reminder|nudge|chase|awkward|forget|forgot|stall|delay|follow\s+up|won'?t\s+pay|never\s+pay|refus.*pay|doesn'?t\s+respond|slow\s+to\s+settle|weeks?|months?)\b/i,
    problem: "Social awkwardness, stalling, or coordination friction during follow-up.",
  },
  {
    theme: "expense_splitting",
    stage: "expense_logging",
    re: /\b(split\s+(?:equally|unequally|by\s+share|itemized|receipt)|itemiz|percentage|custom\s+split|alcohol|veg|non-?veg|fair\s+split|recurring\s+(?:bill|expense))\b/i,
    problem: "Disagreement or difficulty configuring fair/itemized expense splits.",
  },
  {
    theme: "paywall_limits",
    stage: "app_access_paywall",
    re: /\b(paywall|subscription|pro\s+version|annual\s+fee|daily\s+limit|free\s+tier|free\s+user|wait\s+time|countdown|ads?\b|greedy|1399|999)\b/i,
    problem: "Complaint about Splitwise free-tier limits, ads, or subscription pricing.",
  },
  {
    theme: "usability",
    stage: "general_or_unknown",
    re: /\b(ui\b|ux\b|dark\s+mode|crash|freeze|slow|lag|login|sync|widget|navigate|user\s+friendly|easy\s+to\s+use)\b/i,
    problem: "General interface, performance, or usability feedback.",
  },
];

const INDIA_RE =
  /\b(india|indian|inr|rs\.?|rupees?|upi|gpay|google\s?pay|phonepe|paytm|bhim|bengaluru|bangalore|mumbai|delhi|hyderabad|pune|chennai|kolkata|goa|bhai|paisa)\b|₹/i;
const GLOBAL_RE = /\b(usd|eur|gbp|venmo|zelle|cash\s?app|revolut|paypal|monzo|uk|usa|canada|australia)\b|[$£€]/i;

export function runRuleBasedPreview(rawText: string): AnalysisOutput {
  const { redacted, count } = redactPII(rawText);
  const match = RULES.find((r) => r.re.test(redacted));
  const theme = match?.theme ?? "other";
  const stage = match?.stage ?? "general_or_unknown";
  const settlementSet = new Set([
    "settlement_responsibility",
    "balance_clarity",
    "trust_accuracy",
    "payment_recording",
    "coordination",
    "expense_splitting",
    "financial_availability",
  ]);
  const relevant = settlementSet.has(theme);
  const pos = /\b(love|great|best|easy|smooth|helpful|awesome|recommend)\b/i.test(redacted);
  const neg = /\b(worst|waste|bad|hate|confus|wrong|broken|annoying|awkward|scam|fraud|uninstall|stuck|stall|delay|can'?t|won'?t)\b/i.test(redacted);
  const sentiment = neg && !pos ? "negative" : pos && !neg ? "positive" : "neutral";
  const country = INDIA_RE.test(redacted)
    ? "India"
    : GLOBAL_RE.test(redacted)
    ? "Global/other"
    : "Unknown";

  const segment = /\b(flatmate|roommate|rent|wifi|apartment|grocer)\b/i.test(redacted)
    ? "flatmates"
    : /\b(trip|goa|manali|vacation|hotel|flight|weekend)\b/i.test(redacted)
    ? "travel"
    : /\b(couple|partner|wife|husband|boyfriend|girlfriend)\b/i.test(redacted)
    ? "couples"
    : /\b(colleague|office|team\s+lunch|coworker)\b/i.test(redacted)
    ? "colleagues"
    : /\b(friend|friends)\b/i.test(redacted)
    ? "friends"
    : "unknown";

  const quote = redacted.length > 180 ? redacted.slice(0, 180).trim() + "…" : redacted;

  return {
    mode: "rule_based_preview",
    model: "deterministic-rules-v1 (no GROQ_API_KEY configured)",
    redacted_text: redacted,
    pii_items_redacted: count,
    structured: {
      relevant,
      problem_present: sentiment === "negative" || Boolean(match && theme !== "usability"),
      problem_statement: match?.problem ?? "Insufficient specific settlement problem detected in text.",
      theme,
      journey_stage: stage,
      root_cause: { value: match ? "Requires LLM / human review to distinguish stated vs inferred root cause." : "Unknown", status: "unknown" },
      sentiment,
      severity: "unknown",
      user_segment: segment,
      country,
      metric_connection: relevant ? "potential" : theme === "payment_friction" ? "weak" : "none",
      evidence_quote: quote,
      confidence: match ? 0.62 : 0.35,
    },
    note: "Add GROQ_API_KEY to web/.env.local to switch this endpoint to live Groq LLM structured JSON extraction using Prompt A.",
  };
}
