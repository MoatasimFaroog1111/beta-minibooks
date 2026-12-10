// Read at request time (Workers populate env per request) and trim stray spaces/newlines pasted with the values.
const env = (k: string) => (process.env[k] ?? "").trim().replace(/^["']|["']$/g, "");
export const paypalMode = () => (["live", "production", "prod"].includes(env("PAYPAL_ENV").toLowerCase()) ? "live" : "sandbox");
const base = () => (paypalMode() === "live" ? "https://api-m.paypal.com" : "https://api-m.sandbox.paypal.com");
export const paypalClientId = () => env("PAYPAL_CLIENT_ID") || env("NEXT_PUBLIC_PAYPAL_CLIENT_ID");

export const paypalEnvRaw = () => env("PAYPAL_ENV");
export async function accessToken(mode: "live" | "sandbox" = paypalMode()) {
  const id = paypalClientId(), sec = env("PAYPAL_CLIENT_SECRET");
  if (!id || !sec) throw new Error("PayPal credentials missing");
  const url = mode === "live" ? "https://api-m.paypal.com" : "https://api-m.sandbox.paypal.com";
  const r = await fetch(`${url}/v1/oauth2/token`, {
    method: "POST",
    headers: { Authorization: `Basic ${Buffer.from(`${id}:${sec}`).toString("base64")}`, "Content-Type": "application/x-www-form-urlencoded" },
    body: "grant_type=client_credentials", cache: "no-store",
  });
  if (!r.ok) throw new Error(`PayPal auth failed ${r.status} (${mode})`);
  return (await r.json()).access_token as string;
}

export async function createOrder(slug: string, lang: string, title: string, price: string) {
  const t = await accessToken();
  const r = await fetch(`${base()}/v2/checkout/orders`, {
    method: "POST",
    headers: { Authorization: `Bearer ${t}`, "Content-Type": "application/json", "PayPal-Request-Id": crypto.randomUUID() },
    body: JSON.stringify({
      intent: "CAPTURE",
      purchase_units: [{
        custom_id: slug, description: `MiniBook: ${title}`.slice(0, 127),
        amount: { currency_code: "USD", value: price, breakdown: { item_total: { currency_code: "USD", value: price } } },
        items: [{ name: title.slice(0, 127), quantity: "1", category: "DIGITAL_GOODS", sku: `${slug}-${lang}`, unit_amount: { currency_code: "USD", value: price } }],
      }],
      payment_source: { paypal: { experience_context: { shipping_preference: "NO_SHIPPING", user_action: "PAY_NOW", brand_name: "Beta MiniBooks" } } },
    }),
  });
  const j = await r.json();
  if (!r.ok) throw new Error(`createOrder ${r.status}: ${JSON.stringify(j).slice(0, 300)}`);
  return j.id as string;
}

export type Capture = { ok: boolean; slug?: string; orderId: string; amount?: string; payerCountry?: string; reason?: string };

export async function captureOrder(orderId: string, expectedPrice: string): Promise<Capture> {
  if (!/^[A-Z0-9]{10,30}$/.test(orderId)) return { ok: false, orderId, reason: "bad order id" };
  const t = await accessToken();
  let r = await fetch(`${base()}/v2/checkout/orders/${orderId}/capture`, {
    method: "POST", headers: { Authorization: `Bearer ${t}`, "Content-Type": "application/json", "PayPal-Request-Id": `cap-${orderId}` },
  });
  let j = await r.json();
  if (!r.ok && j?.details?.[0]?.issue === "ORDER_ALREADY_CAPTURED") {
    r = await fetch(`${base()}/v2/checkout/orders/${orderId}`, { headers: { Authorization: `Bearer ${t}` } });
    j = await r.json();
  }
  if (!r.ok) return { ok: false, orderId, reason: `capture ${r.status}` };
  const pu = j.purchase_units?.[0];
  const cap = pu?.payments?.captures?.[0];
  const ok = j.status === "COMPLETED" && cap?.status === "COMPLETED" &&
    cap.amount?.currency_code === "USD" && cap.amount?.value === expectedPrice;
  return { ok, orderId, slug: pu?.custom_id ?? cap?.custom_id, amount: cap?.amount?.value, payerCountry: j.payer?.address?.country_code, reason: ok ? undefined : `status ${j.status}/${cap?.status}` };
}
