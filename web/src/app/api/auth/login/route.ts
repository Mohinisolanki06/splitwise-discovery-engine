import { NextResponse } from "next/server";
import { SESSION_COOKIE_NAME, getDemoCredentials, signSession } from "@/lib/auth";
import type { SessionUser } from "@/lib/types";

export async function POST(req: Request) {
  try {
    const body = await req.json();
    const mode = body?.mode === "guest" ? "guest" : "credentials";

    let user: SessionUser;
    if (mode === "guest") {
      user = {
        email: "reviewer@discovery.local",
        name: "Guest Reviewer",
        role: "Reviewer",
      };
    } else {
      const email = String(body?.email || "").trim().toLowerCase();
      const password = String(body?.password || "");
      const demo = getDemoCredentials();
      if (email !== demo.email.toLowerCase() || password !== demo.password) {
        return NextResponse.json(
          { error: "Invalid email or password. Use the demo credentials shown below or click Continue as Reviewer." },
          { status: 401 }
        );
      }
      user = {
        email: demo.email,
        name: "Growth PM Workspace",
        role: "PM Fellow",
      };
    }

    const token = signSession(user);
    const res = NextResponse.json({ user });
    const isHttps =
      req.headers.get("x-forwarded-proto") === "https" ||
      req.url.startsWith("https://");
    res.cookies.set(SESSION_COOKIE_NAME, token, {
      httpOnly: true,
      sameSite: "lax",
      secure: isHttps,
      path: "/",
      maxAge: 60 * 60 * 24 * 7,
    });
    return res;
  } catch {
    return NextResponse.json({ error: "Invalid login request." }, { status: 400 });
  }
}
