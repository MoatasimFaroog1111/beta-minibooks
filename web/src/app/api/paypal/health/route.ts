import { accessToken, paypalClientId, paypalMode } from "@/lib/paypal";

// Non-secret diagnostics: which PayPal environment is active and whether the keys authenticate.
export async function GET() {
  const id = paypalClientId();
  let auth = "ok";
  try { await accessToken(); } catch (e) { auth = (e as Error).message; }
  return Response.json({ mode: paypalMode(), clientIdLength: id.length, clientIdStart: id.slice(0, 3), auth },
    { headers: { "cache-control": "no-store" } });
}
