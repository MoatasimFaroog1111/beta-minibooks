"use client";
import { useEffect, useRef, useState } from "react";
import type { Edition } from "@/lib/books";
import { T } from "@/lib/i18n";

declare global { interface Window { paypal?: any } }

export default function Paywall({ edition: e, price, clientId }: { edition: Edition; price: string; clientId: string }) {
  const t = T[e.lang];
  const box = useRef<HTMLDivElement>(null);
  const [state, setState] = useState<"idle" | "error" | "done">("idle");
  const [restore, setRestore] = useState("");

  useEffect(() => {
    if (!clientId || !box.current) return;
    let cancelled = false;
    const render = () => {
      if (cancelled || !window.paypal || !box.current) return;
      box.current.innerHTML = "";
      window.paypal.Buttons({
        style: { layout: "vertical", color: "gold", shape: "pill", label: "pay" },
        createOrder: async () => {
          const r = await fetch("/api/paypal/create", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ slug: e.slug, lang: e.lang }) });
          const j = await r.json(); if (!r.ok) throw new Error(j.error); return j.id;
        },
        onApprove: async (d: { orderID: string }) => {
          const r = await fetch("/api/paypal/capture", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ orderID: d.orderID, slug: e.slug }) });
          const j = await r.json();
          if (!r.ok) { setState("error"); return; }
          setRestore(location.origin + j.restoreUrl); setState("done");
        },
        onError: () => setState("error"),
      }).render(box.current);
    };
    if (window.paypal) render();
    else {
      const s = document.createElement("script");
      s.src = `https://www.paypal.com/sdk/js?client-id=${encodeURIComponent(clientId)}&currency=USD&intent=capture&components=buttons`;
      s.onload = render; document.head.appendChild(s);
    }
    return () => { cancelled = true; };
  }, [clientId, e.slug, e.lang]);

  if (state === "done") return (
    <div className="max-w-md text-center">
      <p className="font-display text-3xl text-gold">✓ {t.thanks}</p>
      <p className="mt-6 text-sm text-paper/70">{t.restore}</p>
      <input readOnly value={restore} className="mt-2 w-full rounded border border-white/20 bg-black/40 p-2 text-xs" dir="ltr" onFocus={(x) => x.currentTarget.select()} />
      <button className="mt-6 rounded-full bg-gold px-7 py-3 font-semibold text-ink" onClick={() => location.reload()}>→</button>
    </div>
  );

  return (
    <div className="w-full max-w-md text-center">
      {e.cover && <img src={e.cover} alt="" className="mx-auto mb-6 h-40 w-28 rounded object-cover shadow-2xl ring-1 ring-gold/40" />}
      <h3 className="font-display text-3xl md:text-4xl">{t.unlock}</h3>
      <p className="mt-3 text-paper/70">{t.price}</p>
      <div ref={box} className="mt-8 min-h-[120px] rounded-xl bg-white p-4" />
      {!clientId && <p className="mt-4 text-sm text-red-400">Payments not configured.</p>}
      {state === "error" && <p className="mt-4 text-sm text-red-400">{t.payfail}</p>}
    </div>
  );
}
