"use client";
import { useEffect, useState } from "react";
export default function RestoredNotice() {
  const [v, setV] = useState<string | null>(null);
  useEffect(() => { setV(new URLSearchParams(location.search).get("restored")); }, []);
  if (!v) return null;
  return v === "0"
    ? <p className="mb-6 rounded border border-red-400/40 p-3 text-red-300">Invalid restore link.</p>
    : <p className="mb-6 rounded border border-gold/40 p-3 text-gold">✓ Purchase restored on this device · تم استعادة مشترياتك</p>;
}
