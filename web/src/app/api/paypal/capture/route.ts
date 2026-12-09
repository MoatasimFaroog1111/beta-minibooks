import { cookies } from "next/headers";
import { captureOrder } from "@/lib/paypal";
import { bookExists, PRICE_USD } from "@/lib/books";
import { makeToken, cookieName } from "@/lib/unlock";

export async function POST(req: Request) {
  const { orderID, slug } = await req.json().catch(() => ({}));
  if (!bookExists(String(slug))) return Response.json({ error: "unknown book" }, { status: 404 });
  try {
    const c = await captureOrder(String(orderID), PRICE_USD);
    if (!c.ok || c.slug !== slug) {
      console.warn("sale_rejected", JSON.stringify({ ...c, expectedSlug: slug }));
      return Response.json({ error: "payment not verified" }, { status: 402 });
    }
    // Durable sale record in function logs (PayPal remains source of truth).
    console.log("sale_completed", JSON.stringify({ slug, orderId: c.orderId, amount: c.amount, country: c.payerCountry, env: process.env.PAYPAL_ENV ?? "sandbox", at: new Date().toISOString() }));
    const token = makeToken(slug, c.orderId);
    (await cookies()).set(cookieName(slug), token, { httpOnly: true, secure: true, sameSite: "lax", maxAge: 60 * 60 * 24 * 365 * 5, path: "/" });
    return Response.json({ ok: true, restoreUrl: `/unlock?t=${encodeURIComponent(token)}` });
  } catch (e) {
    console.error("paypal_capture_failed", (e as Error).message);
    return Response.json({ error: "capture failed" }, { status: 502 });
  }
}
