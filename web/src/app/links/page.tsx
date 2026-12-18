import Link from "next/link";
import type { Metadata } from "next";
import { getEdition, LANGS, RTL, type Lang } from "@/lib/books";
import BOOKS from "@/generated/books";
import ViewCount from "@/components/ViewCount";

export const metadata: Metadata = {
  title: "Beta MiniBooks · Links",
  description: "Cinematic true stories in 10 minutes. First chapters free.",
};

// Same order as the social posting schedule, so the newest ad is near the top.
const ORDER = ["titanic", "mata-hari", "ibn-battuta", "victor-lustig", "db-cooper", "houdini", "mary-celeste", "garbo", "dyatlov", "voynich"];
const LABEL: Record<Lang, string> = { ar: "العربية", en: "English", fr: "Français", es: "Español" };

export default function Links() {
  const slugs = [...ORDER.filter((s) => s in BOOKS), ...Object.keys(BOOKS).filter((s) => !ORDER.includes(s))];
  return (
    <main className="mx-auto max-w-md px-4 py-8">
      <header className="mb-6 text-center">
        <p className="text-gold text-xs tracking-[0.4em] uppercase">Beta</p>
        <h1 className="font-display text-4xl">MiniBooks</h1>
        <p className="mt-2 text-sm text-paper/70">True stories in 10 minutes · First 3 chapters free</p>
        <p className="mt-1 text-sm text-paper/70" dir="rtl">قصص حقيقية في 10 دقائق · أول 3 فصول مجانًا</p>
      </header>
      <ul className="space-y-4">
        {slugs.map((slug) => {
          const en = getEdition(slug, "en");
          const ar = getEdition(slug, "ar");
          const cover = en?.cover ?? ar?.cover;
          return (
            <li key={slug} id={slug} className="overflow-hidden rounded-lg bg-black ring-1 ring-white/10">
              <div className="flex gap-3 p-3">
                {cover && <img src={cover} alt="" className="h-24 w-[72px] flex-none rounded object-cover" />}
                <div className="min-w-0">
                  <h2 className="font-display text-lg leading-tight">{en?.title}</h2>
                  {ar && <p className="mt-1 text-sm text-paper/70" dir="rtl">{ar.title}</p>}
                  <ViewCount slug={slug} className="mt-2 text-xs text-paper/60" />
                </div>
              </div>
              <div className="grid grid-cols-4 border-t border-white/10 text-center text-sm">
                {LANGS.filter((l) => getEdition(slug, l)).map((l) => (
                  <Link key={l} href={`/${l}/${slug}`} dir={RTL[l] ? "rtl" : "ltr"}
                    className="py-3 text-gold hover:bg-white/5">{LABEL[l]}</Link>
                ))}
              </div>
            </li>
          );
        })}
      </ul>
      <p className="mt-8 text-center text-xs text-paper/50">$0.99 · PayPal</p>
    </main>
  );
}
