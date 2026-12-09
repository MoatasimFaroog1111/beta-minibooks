import { cookies } from "next/headers";
import { verifyToken, cookieName } from "@/lib/unlock";

// Restore a purchase on another device from the receipt link.
export async function GET(req: Request) {
  const url = new URL(req.url);
  const t = url.searchParams.get("t") ?? "";
  const slug = t.split(".")[0];
  if (slug && verifyToken(t, slug)) {
    (await cookies()).set(cookieName(slug), t, { httpOnly: true, secure: true, sameSite: "lax", maxAge: 60 * 60 * 24 * 365 * 5, path: "/" });
    return Response.redirect(new URL(`/?restored=${slug}`, url), 303);
  }
  return Response.redirect(new URL("/?restored=0", url), 303);
}
