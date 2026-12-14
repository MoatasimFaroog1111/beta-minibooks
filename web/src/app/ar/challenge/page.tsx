import type { Metadata } from "next";
import Challenge from "./Challenge";

const url = "https://beta-minibooks.moatasim1111.workers.dev/ar/challenge";
const title = "فاتورة الغد | تحدي ميني بوك";
const description = "عندك ٢٠ ثانية… وش قرارك؟ مشهد تفاعلي تخيّلي مجاني من ميني بوك.";

export const metadata: Metadata = {
  title,
  description,
  alternates: { canonical: url },
  openGraph: { type: "website", url, title, description, locale: "ar_SA", siteName: "Beta MiniBooks" },
  twitter: { card: "summary", title, description }
};

export default function Page() {
  return <Challenge />;
}
