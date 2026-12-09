import { notFound } from "next/navigation";
import { cookies } from "next/headers";
import type { Metadata } from "next";
import { getEdition, FREE_CHAPTERS, RTL, PRICE_USD, type Lang } from "@/lib/books";
import { verifyToken, cookieName } from "@/lib/unlock";
import Reader from "@/components/Reader";

// Reads the purchase cookie on every request.

type P = { params: Promise<{ lang: string; slug: string }> };

export async function generateMetadata({ params }: P): Promise<Metadata> {
  const { lang, slug } = await params;
  const e = getEdition(slug, lang as Lang);
  if (!e) return {};
  return { title: `${e.title} — Beta MiniBooks`, description: e.hook, openGraph: { title: e.title, description: e.hook, images: e.cover ? [e.cover] : [] } };
}

export default async function BookPage({ params }: P) {
  const { lang, slug } = await params;
  const e = getEdition(slug, lang as Lang);
  if (!e) notFound();
  const unlocked = verifyToken((await cookies()).get(cookieName(slug))?.value, slug);
  // Locked chapter text never leaves the server.
  const chapters = e.chapters.map((c, i) => (unlocked || i < FREE_CHAPTERS ? c : { ...c, text: "" }));
  return (
    <div dir={RTL[e.lang] ? "rtl" : "ltr"} lang={e.lang}>
      <Reader edition={{ ...e, chapters }} unlocked={unlocked} free={FREE_CHAPTERS} price={PRICE_USD}
        paypalClientId={process.env.PAYPAL_CLIENT_ID || process.env.NEXT_PUBLIC_PAYPAL_CLIENT_ID || ""} />
    </div>
  );
}
