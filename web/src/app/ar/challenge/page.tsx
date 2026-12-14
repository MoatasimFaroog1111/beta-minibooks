import type { Metadata } from "next";
import Challenge from "./Challenge";

export const metadata: Metadata = {
  title: "فاتورة الغد | تحدي ميني بوك",
  description: "عندك ٢٠ ثانية… وش قرارك؟ مشهد تفاعلي تخيّلي مجاني من ميني بوك."
};

export default function Page() {
  return <Challenge />;
}
