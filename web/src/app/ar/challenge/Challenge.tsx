"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { DECISIONS, elapsedSeconds, readRef, shareMessage } from "@/lib/receipt-challenge.mjs";

type Choice = keyof typeof DECISIONS;
const action =
  "min-h-12 rounded-md border border-gold/55 px-4 py-3 text-center font-semibold text-gold hover:bg-gold/10 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-gold";

export default function Challenge() {
  const [choice, setChoice] = useState<Choice | null>(null);
  const [seconds, setSeconds] = useState<number | null>(null);
  const [includeTime, setIncludeTime] = useState(false);
  const [notice, setNotice] = useState("");
  const [manual, setManual] = useState("");
  const began = useRef(0);
  const referred = useRef(false);
  const result = useRef<HTMLHeadingElement>(null);
  const start = useRef<HTMLHeadingElement>(null);
  const shareInput = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    began.current = performance.now();
    const refs = new URLSearchParams(window.location.search).getAll("r");
    referred.current = refs.length === 1 && readRef(refs[0]) !== null;
  }, []);
  useEffect(() => { if (choice !== null) result.current?.focus(); }, [choice]);
  useEffect(() => { if (manual) { shareInput.current?.focus(); shareInput.current?.select(); } }, [manual]);

  function decide(next: Choice) {
    if (choice !== null) return;
    setSeconds(began.current ? elapsedSeconds(began.current, performance.now()) : null);
    setChoice(next);
  }

  function restart() {
    setChoice(null);
    setManual("");
    setNotice("");
    setIncludeTime(false);
    began.current = performance.now();
    requestAnimationFrame(() => start.current?.focus());
  }

  async function share(useNative: boolean) {
    setNotice("");
    setManual("");
    const url = new URL("/ar/challenge", window.location.origin);
    // Mint a new anonymous share code rather than forwarding a received one.
    if (window.crypto?.getRandomValues) {
      const bytes = window.crypto.getRandomValues(new Uint8Array(8));
      const opaque = Array.from(bytes, n => n.toString(16).padStart(2, "0")).join("");
      url.searchParams.set("r", opaque);
    }
    const message = shareMessage(includeTime ? seconds : null);
    if (useNative && navigator.share) {
      try { await navigator.share({ text: message, url: url.href }); return; }
      catch (error) { if (error instanceof DOMException && error.name === "AbortError") return; }
    }
    const payload = message + "\n" + url.href;
    try {
      if (!navigator.clipboard?.writeText) throw new Error("clipboard unavailable");
      await navigator.clipboard.writeText(payload);
      setNotice("تم النسخ. الرابط ما يكشف النهاية.");
    } catch {
      setManual(payload);
      setNotice("حدّد النص وانسخه للمشاركة.");
    }
  }

  const scene = choice ? DECISIONS[choice] : null;
  return (
    <main className="mx-auto max-w-2xl px-4 py-10 sm:px-8" dir="rtl" lang="ar">
      <p className="text-center text-sm text-gold">ميني بوك · قصة تفاعلية قصيرة</p>
      <div className="mt-5 rounded-2xl border border-gold/25 bg-black/35 p-5 sm:p-8">
        {!scene ? <>
          <h1 ref={start} tabIndex={-1} className="text-3xl font-bold leading-snug text-paper sm:text-4xl">
            عندك ٢٠ ثانية… وش قرارك؟
          </h1>
          <p className="mt-4 leading-relaxed text-paper/85">خرجت لك فاتورة ما طلبتها. عليها اسمك وتاريخ بكرة. وفي الأسفل رقم وعنوان. وش تسوي؟</p>
          <section aria-label="إيصال تخيلي" className="my-6 space-y-3 rounded-lg border border-dashed border-gold/55 bg-gold/10 p-4">
            <h2 className="border-b border-gold/30 pb-2 text-lg font-bold text-gold">فاتورة الغد</h2>
            <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2">
              <dt>التاريخ</dt><dd>غدًا</dd>
              <dt>اسم المشتري</dt><dd>اسمك</dd>
              <dt>الرقم</dt><dd>آخره ٠٠٠</dd>
              <dt>المكان</dt><dd>آخر الشارع</dd>
            </dl>
            <p className="text-sm text-paper/75">إيصال تخيّلي. الرقم والعنوان ليسا حقيقيين.</p>
          </section>
          <div className="grid gap-3 sm:grid-cols-2">
            {(Object.keys(DECISIONS) as Choice[]).map(value => <button type="button" key={value} className={action} onClick={() => decide(value)}>{DECISIONS[value].label}</button>)}
          </div>
          <p className="mt-3 text-xs text-paper/75">خذ وقتك: القصة ما تقفل إذا مرّت ٢٠ ثانية.</p>
        </> : <>
          <p className="text-sm text-gold">فاتورة الغد · نهاية اختيارك</p>
          <h1 ref={result} tabIndex={-1} className="mt-3 text-3xl font-bold leading-snug text-paper">{scene.title}</h1>
          {scene.paragraphs.map(part => <p key={part} className="mt-4 leading-loose text-paper/90">{part}</p>)}
          <p className="my-5 rounded-md border border-gold/30 bg-gold/10 p-4 leading-loose text-paper">{scene.ending}</p>
          <p className="mb-4 text-sm text-paper/75">هذه نهاية المشهد التخيّلي المجاني، وليست فصلًا من كتاب منشور.</p>
          <Link href="/links" className={action + " block bg-gold/10"}>تصفّح كتب ميني بوك</Link>
          {seconds !== null && <label className="mt-5 flex min-h-12 items-center gap-2 text-sm text-paper/90">
            <input type="checkbox" className="size-5 accent-gold" checked={includeTime} onChange={event => setIncludeTime(event.target.checked)} />
            أضف مدة اختياري للمشاركة ({seconds.toLocaleString("ar")} ثانية)
          </label>}
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <button type="button" className={action} onClick={() => void share(true)}>شارك بدون حرق</button>
            <button type="button" className={action} onClick={() => void share(false)}>انسخ الرابط والنص</button>
          </div>
          <p role="status" className="mt-3 text-sm text-paper/85">{notice}</p>
          {manual && <textarea ref={shareInput} rows={4} readOnly value={manual} aria-label="نص المشاركة والرابط" className="mt-2 w-full rounded-md border border-gold/55 bg-black p-2 text-paper" />}
          <button type="button" onClick={restart} className="mt-4 min-h-12 text-sm text-gold underline focus-visible:outline-2 focus-visible:outline-gold">جرّب القرار الآخر</button>
        </>}
      </div>
    </main>
  );
}