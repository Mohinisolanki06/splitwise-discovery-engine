import crypto from "crypto";
import type { SessionUser } from "./types";

export const SESSION_COOKIE_NAME = "sw_discovery_session";
const DEFAULT_SECRET = "splitwise-discovery-local-session-secret-change-in-prod";

function getSecret(): string {
  return process.env.SESSION_SECRET || DEFAULT_SECRET;
}

export function getDemoCredentials() {
  return {
    email: process.env.DEMO_USER_EMAIL || "fellow@discovery.local",
    password: process.env.DEMO_USER_PASSWORD || "splitwise2026",
  };
}

export function signSession(user: SessionUser): string {
  const payload = Buffer.from(
    JSON.stringify({
      email: user.email,
      name: user.name,
      role: user.role,
      exp: Date.now() + 1000 * 60 * 60 * 24 * 7, // 7 days
    })
  ).toString("base64url");
  const sig = crypto
    .createHmac("sha256", getSecret())
    .update(payload)
    .digest("base64url");
  return `${payload}.${sig}`;
}

export function verifySession(token: string | undefined): SessionUser | null {
  if (!token) return null;
  const parts = token.split(".");
  if (parts.length !== 2) return null;
  const [payload, sig] = parts;
  if (!payload || !sig) return null;

  const expected = crypto
    .createHmac("sha256", getSecret())
    .update(payload)
    .digest("base64url");

  try {
    const a = Buffer.from(sig);
    const b = Buffer.from(expected);
    if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) return null;
    const data = JSON.parse(Buffer.from(payload, "base64url").toString("utf8"));
    if (!data.exp || Date.now() > data.exp) return null;
    return {
      email: String(data.email),
      name: String(data.name),
      role: data.role === "PM Fellow" ? "PM Fellow" : "Reviewer",
    };
  } catch {
    return null;
  }
}
