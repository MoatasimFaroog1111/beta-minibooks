import crypto from "node:crypto";

// Signed, stateless unlock token: "<slug>.<orderId>.<sig>"
function secret() {
  const s = process.env.UNLOCK_SECRET;
  if (!s || s.length < 32) throw new Error("UNLOCK_SECRET missing or too short");
  return s;
}
function sign(payload: string) {
  return crypto.createHmac("sha256", secret()).update(payload).digest("base64url");
}
export function makeToken(slug: string, orderId: string) {
  const p = `${slug}.${orderId}`;
  return `${p}.${sign(p)}`;
}
export function verifyToken(token: string | undefined, slug: string): boolean {
  if (!token) return false;
  const parts = token.split(".");
  if (parts.length !== 3 || parts[0] !== slug) return false;
  const expected = sign(`${parts[0]}.${parts[1]}`);
  const a = Buffer.from(parts[2]), b = Buffer.from(expected);
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}
export const cookieName = (slug: string) => `mb_${slug}`;
