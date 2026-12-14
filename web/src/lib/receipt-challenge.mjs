export const DECISIONS = Object.freeze({
  call: {
    label: "تتصل بالرقم",
    title: "المكالمة التي لم تُسجَّل",
    paragraphs: [
      "قبل أول رنّة، سمعت صوتك على الطرف الثاني: «لا تدخل من الباب. شوف آخر رقم في الإيصال». أدرتَ الورقة. الرقم الأخير صار صفرًا، وتحتَه اسمك.",
      "طلب منك صوتك تمزيق الورقة. مزّقتها. صباحًا، رأيت المكان في نشرة الأخبار: واجهة أُغلقت بعد بلاغ عند منتصف الليل. حفظت التسجيل، لكن الملف لم يحمل سوى صوت تمزيق ورقة."
    ],
    ending: "في الإيصال الذي احتفظت به آلة الطباعة اختفى اسمك. وظهر سطر جديد: أُلغي الطلب."
  },
  go: {
    label: "تروح للمكان",
    title: "الطاولة المحجوزة",
    paragraphs: [
      "ما لقيت عنوان متجر، بل مقهى مُغلق. في الداخل طاولة لشخصين وإيصال مطابق، إلا أن الرقم المكتوب عليه كان رقم هاتفك.",
      "رفعت كوبًا كان لا يزال دافئًا. تحته قلم وسطر ناقص: «أوافق على أن يُتخذ قراري بدلًا منّي». شطبت الجملة وكتبت: «أختار بنفسي». فانطفأ الضوء."
    ],
    ending: "صباحًا، كان المقهى مفتوحًا عاديًا. لم يتذكرك أحد؛ وحدها الفاتورة تذكّرت. ظهر عليها: لا شيء مستحق."
  }
});
/** @param {unknown} input */
export function readRef(input) {
 return typeof input === "string" && /^[0-9a-f]{16}$/.test(input) ? input : null;
}
/** @param {number | null} seconds */
export function shareMessage(seconds) {
 const challenge = "عندك ٢٠ ثانية… وش قرارك؟ جرّب تحدي «فاتورة الغد» من ميني بوك، بدون حرق.";
 if (seconds === null || !Number.isSafeInteger(seconds) || seconds < 0 || seconds > 3600) return challenge;
 return "اتخذت قراري في " + seconds + " ثانية. " + challenge;
}
/** @param {number} start @param {number} finish */
export function elapsedSeconds(start, finish) {
 return Math.ceil(Math.max(0, finish - start) / 1000);
}
