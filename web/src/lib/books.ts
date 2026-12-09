import fs from "node:fs";
import path from "node:path";

export type Lang = "en" | "ar" | "fr" | "es";
export const LANGS: Lang[] = ["en", "ar", "fr", "es"];
export const RTL: Record<Lang, boolean> = { en: false, ar: true, fr: false, es: false };
export const FREE_CHAPTERS = 3;
export const PRICE_USD = "0.99";

export type Chapter = { n: number; title: string; text: string; image?: string };
export type Edition = {
  slug: string; lang: Lang; title: string; subtitle: string; hook: string;
  cover?: string; minutes: number; chapters: Chapter[];
};

const ROOT = path.join(process.cwd(), "content", "books");

export function listBooks(lang?: Lang): Edition[] {
  if (!fs.existsSync(ROOT)) return [];
  const out: Edition[] = [];
  for (const slug of fs.readdirSync(ROOT)) {
    for (const l of LANGS) {
      if (lang && l !== lang) continue;
      const e = getEdition(slug, l);
      if (e) out.push(e);
    }
  }
  return out;
}

export function getEdition(slug: string, lang: Lang): Edition | null {
  if (!/^[a-z0-9-]+$/.test(slug) || !LANGS.includes(lang)) return null;
  const f = path.join(ROOT, slug, `${lang}.json`);
  if (!fs.existsSync(f)) return null;
  const raw = JSON.parse(fs.readFileSync(f, "utf8"));
  const words = raw.chapters.reduce((s: number, c: Chapter) => s + c.text.split(/\s+/).length, 0);
  return { ...raw, slug, lang, minutes: Math.max(1, Math.round(words / 220)) };
}

export function bookExists(slug: string): boolean {
  return LANGS.some((l) => getEdition(slug, l));
}
