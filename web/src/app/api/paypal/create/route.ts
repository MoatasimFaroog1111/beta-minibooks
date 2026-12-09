import { createOrder } from "@/lib/paypal";
import { getEdition, PRICE_USD, type Lang } from "@/lib/books";

export async function POST(req: Request) {
  const { slug, lang } = await req.json().catch(() => ({}));
  const ed = getEdition(String(slug), String(lang) as Lang);
  if (!ed) return Response.json({ error: "unknown book" }, { status: 404 });
  try {
    const id = await createOrder(ed.slug, ed.lang, ed.title, PRICE_USD);
    return Response.json({ id });
  } catch (e) {
    console.error("paypal_create_failed", (e as Error).message);
    return Response.json({ error: "payment unavailable" }, { status: 502 });
  }
}
