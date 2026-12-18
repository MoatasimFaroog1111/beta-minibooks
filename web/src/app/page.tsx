import Link from "next/link";
import { listBooks, RTL } from "@/lib/books";
import { T } from "@/lib/i18n";
import RestoredNotice from "@/components/RestoredNotice";
import ViewCount from "@/components/ViewCount";

export default function Home() {
  const books = listBooks();
  return (
    <main className="mx-auto max-w-6xl px-5 py-10">
      <header className="mb-10 flex items-end justify-between">
        <div>
          <p className="text-gold text-xs tracking-[0.4em] uppercase">Beta</p>
          <h1 className="font-display text-4xl md:text-6xl">MiniBooks</h1>
          <p className="mt-2 text-paper/60">{T.en.tagline} · {T.ar.tagline}</p>
        </div>
      </header>
      <RestoredNotice />
      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {books.map((b) => (
          <Link key={b.slug + b.lang} href={`/${b.lang}/${b.slug}`} dir={RTL[b.lang] ? "rtl" : "ltr"}
            className="group relative block aspect-[3/4] overflow-hidden rounded-lg bg-black ring-1 ring-white/10">
            {b.cover && <img src={b.cover} alt="" className="absolute inset-0 h-full w-full object-cover transition duration-700 group-hover:scale-105" />}
            <div className="absolute inset-0 bg-gradient-to-t from-black via-black/40 to-transparent" />
            <ViewCount slug={b.slug} className="absolute top-3 end-3 rounded-full bg-black/60 px-2 py-0.5 text-xs text-paper/90 ring-1 ring-white/15" />
            <div className="absolute inset-x-0 bottom-0 p-5">
              <span className="rounded-full border border-gold/50 px-2 py-0.5 text-[10px] tracking-widest text-gold uppercase">{b.lang} · {b.minutes} {T[b.lang].min}</span>
              <h2 className="font-display mt-3 text-2xl leading-tight">{b.title}</h2>
              <p className="mt-1 text-sm text-paper/70">{b.subtitle}</p>
            </div>
          </Link>
        ))}
      </div>
    </main>
  );
}
