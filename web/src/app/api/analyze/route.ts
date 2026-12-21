import { NextResponse } from "next/server";
import { redactPII, runRuleBasedPreview } from "@/lib/classifier";
import { PROMPT_A_CLASSIFICATION } from "@/lib/prompts";

export async function POST(req: Request) {
  try {
    const body = await req.json();
    const rawText = String(body?.text || "").trim();
    if (rawText.length < 8) {
      return NextResponse.json(
        { error: "Please enter at least 8 characters of public feedback text." },
        { status: 400 }
      );
    }

    const { redacted, count } = redactPII(rawText);
    const groqKey = process.env.GROQ_API_KEY?.trim();

    if (!groqKey) {
      return NextResponse.json(runRuleBasedPreview(rawText));
    }

    const model = process.env.GROQ_MODEL || "openai/gpt-oss-120b";
    const resp = await fetch("https://api.groq.com/openai/v1/chat/completions", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${groqKey}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        model,
        temperature: 0.0,
        response_format: { type: "json_object" },
        messages: [
          { role: "system", content: PROMPT_A_CLASSIFICATION },
          { role: "user", content: `Feedback text (PII redacted):\n"""${redacted}"""` },
        ],
      }),
    });

    if (!resp.ok) {
      const fallback = runRuleBasedPreview(rawText);
      return NextResponse.json({
        ...fallback,
        note: `Groq API returned HTTP ${resp.status}; fell back to deterministic rule-based preview.`,
      });
    }

    const json = await resp.json();
    const content = json?.choices?.[0]?.message?.content || "{}";
    const parsed = JSON.parse(content);
    if (parsed.relevance_label) {
      parsed.relevant = parsed.relevance_label === "relevant";
    }
    if (!parsed.geography_evidence) {
      parsed.geography_evidence = "none";
    }

    return NextResponse.json({
      mode: "groq_llm",
      model,
      redacted_text: redacted,
      pii_items_redacted: count,
      structured: parsed,
      note: "Live structured JSON extraction returned by Groq API using Prompt v2.0 / Taxonomy v2.0.",
    });
  } catch (err) {
    return NextResponse.json(
      { error: `Analysis failed: ${err instanceof Error ? err.message : "unknown error"}` },
      { status: 500 }
    );
  }
}
