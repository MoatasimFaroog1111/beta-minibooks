"use client";
import { useEffect, useState } from "react";

// One request per page for all counts, shared by every ViewCount on it.
let all: Promise<Record<string, number>> | null = null;
const loadAll = (): Promise<Record<string, number>> =>
  (all ??= fetch("/api/views").then((r) => (r.ok ? r.json() : {})).catch(() => ({})) as Promise<Record<string, number>>);

const fmt = (n: number) => new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 }).format(n);
const DAY = 24 * 60 * 60 * 1000;

// Shows 👁 + views for a book. With `track`, also counts this visit (once per browser per day).
export default function ViewCount({ slug, track = false, className = "" }: { slug: string; track?: boolean; className?: string }) {
  const [views, setViews] = useState<number | null>(null);

  useEffect(() => {
    let live = true;
    const key = `mb_viewed_${slug}`;
    let seen = 0;
    try { seen = Number(localStorage.getItem(key) ?? 0); } catch {}
    if (track && Date.now() - seen > DAY) {
      try { localStorage.setItem(key, String(Date.now())); } catch {}
      fetch("/api/views", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ slug }) })
        .then((r) => (r.ok ? r.json() : null))
        .then((j) => { if (live && j && typeof j.views === "number") setViews(j.views); })
        .catch(() => {});
    } else {
      loadAll().then((m) => { if (live) setViews(m[slug] ?? 0); });
    }
    return () => { live = false; };
  }, [slug, track]);

  if (views === null) return null;
  return (
    <span className={`inline-flex items-center gap-1 tabular-nums ${className}`} title={`${views.toLocaleString("en")} views`} dir="ltr">
      <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" />
        <circle cx="12" cy="12" r="3" />
      </svg>
      <span aria-label={`${views} views`}>{fmt(views)}</span>
    </span>
  );
}
