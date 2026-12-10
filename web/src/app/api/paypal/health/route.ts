import { accessToken, paypalClientId, paypalEnvRaw, paypalMode } from "@/lib/paypal";

// Non-secret diagnostics: which PayPal environment is active and whether the keys authenticate there.
export async function GET() {
  const id = paypalClientId(), raw = paypalEnvRaw();
  const check = async (m: "live" | "sandbox") => { try { await accessToken(m); return "ok"; } catch (e) { return (e as Error).message; } };
  const [sandbox, live] = await Promise.all([check("sandbox"), check("live")]);
  return Response.json({ mode: paypalMode(), envValueLength: raw.length, envValueIsKnown: ["live", "production", "prod", "sandbox"].includes(raw.toLowerCase()),
    clientIdLength: id.length, clientIdStart: id.slice(0, 3), keysValidIn: { sandbox: sandbox === "ok", live: live === "ok" } },
    { headers: { "cache-control": "no-store" } });
}
