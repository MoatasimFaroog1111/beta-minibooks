"use client";
import { useEffect, useRef, useState, useCallback } from "react";
import Link from "next/link";
import type { Edition } from "@/lib/books";
import { T } from "@/lib/i18n";
import Paywall from "./Paywall";
import ViewCount from "./ViewCount";

type Props = { edition: Edition; unlocked: boolean; free: number; price: string; paypalClientId: string };

export default function Reader({ edition: e, unlocked, free, price, paypalClientId }: Props) {
  const t = T[e.lang];
  const track = useRef<HTMLDivElement>(null);
  const [page, setPage] = useState(0);
  const visible = unlocked ? e.chapters : e.chapters.slice(0, free);
  const total = 1 + visible.length + 1; // cover + chapters + paywall/end

  const go = useCallback((i: number) => {
    const el = track.current?.children[Math.max(0, Math.min(total - 1, i))] as HTMLElement | undefined;
    el?.scrollIntoView({ behavior: "smooth", inline: "start", block: "nearest" });
  }, [total]);

  useEffect(() => {
    const root = track.current; if (!root) return;
    const io = new IntersectionObserver((ents) => ents.forEach((x) => {
      if (x.isIntersecting) setPage(Array.from(root.children).indexOf(x.target));
    }), { root, threshold: 0.6 });
    Array.from(root.children).forEach((c) => io.observe(c));
    const key = (k: KeyboardEvent) => {
      const fwd = e.lang === "ar" ? "ArrowLeft" : "ArrowRight", back = e.lang === "ar" ? "ArrowRight" : "ArrowLeft";
      if (k.key === fwd) go(page + 1); if (k.key === back) go(page - 1);
    };
    window.addEventListener("keydown", key);
    return () => { io.disconnect(); window.removeEventListener("keydown", key); };
  }, [go, page, e.lang]);

  return (
    <div className="relative h-dvh overflow-hidden">
      <div className="absolute inset-x-0 top-0 z-20 h-0.5 bg-white/10">
        <div className="h-full bg-gold transition-all duration-500" style={{ width: `${((page + 1) / total) * 100}%` }} />
      </div>
      <Link href="/" className="absolute top-4 z-20 text-xs tracking-[0.3em] text-paper/60 uppercase start-5">Beta MiniBooks</Link>

      {page > 0 && <button aria-label="Previous" onClick={() => go(page - 1)} className="absolute top-1/2 z-20 hidden h-12 w-12 -translate-y-1/2 items-center justify-center rounded-full bg-ink/70 text-2xl text-gold ring-1 ring-gold/40 hover:bg-gold hover:text-ink md:flex start-4">{e.lang === "ar" ? "→" : "←"}</button>}
      {page < total - 1 && <button aria-label="Next" onClick={() => go(page + 1)} className="absolute top-1/2 z-20 hidden h-12 w-12 -translate-y-1/2 items-center justify-center rounded-full bg-ink/70 text-2xl text-gold ring-1 ring-gold/40 hover:bg-gold hover:text-ink md:flex end-4">{e.lang === "ar" ? "←" : "→"}</button>}
      <div ref={track} className="snap-x-book flex h-full overflow-x-auto">
        {/* Cover */}
        <section className="grain relative flex h-full w-full shrink-0 items-end">
          {e.cover && <img src={e.cover} alt="" className="absolute inset-0 h-full w-full object-cover" />}
          <div className="absolute inset-0 bg-gradient-to-t from-ink via-ink/75 to-ink/10" />
          <div className="relative mx-auto w-full max-w-3xl px-6 pb-16 [text-shadow:0_2px_12px_rgba(0,0,0,.85)]">
            <div className="flex flex-wrap items-center gap-2">
              <p className="inline-block rounded bg-ink/70 px-2 py-1 text-xs tracking-[0.3em] text-gold uppercase">{e.minutes} {t.min} · {t.free}</p>
              <ViewCount slug={e.slug} track className="rounded bg-ink/70 px-2 py-1 text-xs text-paper/90" />
            </div>
            <h1 className="font-display mt-4 text-5xl leading-[1.05] md:text-7xl">{e.title}</h1>
            <p className="mt-4 max-w-xl text-lg text-paper/80">{e.subtitle}</p>
            <p className="font-display mt-6 max-w-xl text-xl text-paper italic">“{e.hook}”</p>
            <button onClick={() => go(1)} className="mt-8 rounded-full bg-gold px-7 py-3 font-semibold text-ink">{t.read} {e.lang === "ar" ? "←" : "→"}</button>
          </div>
        </section>

        {visible.map((c) => (
          <section key={c.n} className="h-full w-full shrink-0 overflow-y-auto md:grid md:grid-cols-2">
            <div className="grain relative h-[42dvh] md:sticky md:top-0 md:h-dvh">
              {c.image && <img src={c.image} alt="" loading="lazy" className="absolute inset-0 h-full w-full object-cover" />}
              <div className="absolute inset-0 bg-gradient-to-t from-ink to-transparent md:bg-gradient-to-r rtl:md:bg-gradient-to-l md:from-transparent md:to-ink" />
            </div>
            <article className="mx-auto max-w-xl px-6 py-10 md:py-20">
              <p className="text-xs tracking-[0.35em] text-gold uppercase">{t.chapter} {c.n}</p>
              <h2 className="font-display mt-2 mb-8 text-3xl md:text-4xl">{c.title}</h2>
              <div className="prose-book dropcap text-paper/90">
                {c.text.split(/\n+/).filter(Boolean).map((p, i) => <p key={i}>{p}</p>)}
              </div>
              {c.n === e.chapters.length && <p className="font-display mt-10 text-center text-2xl text-gold">— {t.end} —</p>}
              <button onClick={() => go(c.n + 1)} className="mx-auto mt-10 block rounded-full border border-gold/60 px-6 py-3 text-sm tracking-widest text-gold uppercase hover:bg-gold hover:text-ink">{c.n < visible.length || !unlocked ? t.next : t.end} {e.lang === "ar" ? "←" : "→"}</button>
            </article>
          </section>
        ))}

        <section className="flex h-full w-full shrink-0 items-center justify-center px-6">
          {unlocked
            ? <div className="text-center"><p className="font-display text-4xl text-gold">{t.end}</p><Link href="/" className="mt-6 inline-block underline">{t.more}</Link></div>
            : <Paywall edition={e} price={price} clientId={paypalClientId} />}
        </section>
      </div>
    </div>
  );
}
