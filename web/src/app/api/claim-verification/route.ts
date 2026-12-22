import fs from "fs";
import path from "path";
import { NextResponse } from "next/server";

const ALLOWED_LABELS = new Set([
  "",
  "supported",
  "partially_supported",
  "unsupported",
  "unable_to_determine",
]);

function escapeCsv(val: unknown): string {
  const s = String(val ?? "");
  return `"${s.replaceAll('"', '""')}"`;
}

function parseCsvLine(line: string): string[] {
  const out: string[] = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === "," && !inQuotes) {
      out.push(cur);
      cur = "";
    } else {
      cur += ch;
    }
  }
  out.push(cur);
  return out;
}

const CLAIM_CSV_PATH = path.resolve(process.cwd(), "..", "evaluation", "claim_verification.csv");

export async function GET() {
  try {
    if (!fs.existsSync(CLAIM_CSV_PATH)) {
      return NextResponse.json({ rows: [], persisted: false });
    }
    const raw = fs.readFileSync(CLAIM_CSV_PATH, "utf8");
    const lines = raw.split(/\r?\n/).filter((l) => l.trim().length > 0);
    if (lines.length < 2) return NextResponse.json({ rows: [], persisted: true });
    const headers = parseCsvLine(lines[0]);
    const rows = lines.slice(1).map((ln) => {
      const vals = parseCsvLine(ln);
      const obj: Record<string, string> = {};
      headers.forEach((h, i) => {
        obj[h] = vals[i] ?? "";
      });
      return obj;
    });
    return NextResponse.json({ rows, persisted: true });
  } catch (err) {
    return NextResponse.json(
      { error: `Failed to read claim_verification.csv: ${err instanceof Error ? err.message : "unknown"}` },
      { status: 500 }
    );
  }
}

export async function POST(req: Request) {
  try {
    const body = await req.json();
    const reviews = body?.reviews as Record<string, { support_label?: string; reviewer_note?: string }>;
    if (!reviews || typeof reviews !== "object") {
      return NextResponse.json({ error: "Invalid reviews payload." }, { status: 400 });
    }
    if (!fs.existsSync(CLAIM_CSV_PATH)) {
      return NextResponse.json(
        { error: "Read-only deployment environment (use Export Claim Reviews CSV instead)." },
        { status: 403 }
      );
    }

    const raw = fs.readFileSync(CLAIM_CSV_PATH, "utf8");
    const lines = raw.split(/\r?\n/).filter((l) => l.trim().length > 0);
    const headers = parseCsvLine(lines[0]);
    const fidIdx = headers.indexOf("feedback_id");
    const labelIdx = headers.indexOf("support_label");
    const noteIdx = headers.indexOf("reviewer_note");
    if (fidIdx === -1 || labelIdx === -1 || noteIdx === -1) {
      return NextResponse.json({ error: "Missing expected columns in claim_verification.csv." }, { status: 500 });
    }

    let savedCount = 0;
    const updatedLines = [headers.join(",")];
    for (let i = 1; i < lines.length; i++) {
      const cols = parseCsvLine(lines[i]);
      const fid = cols[fidIdx];
      const patch = reviews[fid];
      if (patch) {
        const lbl = String(patch.support_label ?? "").trim().toLowerCase();
        if (!ALLOWED_LABELS.has(lbl)) {
          return NextResponse.json({ error: `Invalid support_label '${lbl}' for ${fid}` }, { status: 400 });
        }
        cols[labelIdx] = lbl;
        cols[noteIdx] = String(patch.reviewer_note ?? "").trim();
        if (lbl !== "") savedCount++;
      } else if ((cols[labelIdx] ?? "").trim() !== "") {
        savedCount++;
      }
      updatedLines.push(headers.map((_, idx) => escapeCsv(cols[idx] ?? "")).join(","));
    }

    fs.writeFileSync(CLAIM_CSV_PATH, updatedLines.join("\n") + "\n", "utf8");
    return NextResponse.json({
      ok: true,
      savedCount,
      totalRows: lines.length - 1,
      path: "evaluation/claim_verification.csv",
    });
  } catch (err) {
    return NextResponse.json(
      { error: `Failed to save reviews: ${err instanceof Error ? err.message : "unknown"}` },
      { status: 500 }
    );
  }
}
