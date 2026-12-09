# Beta MiniBooks - authoring engine (open-weight: Qwen3-14B, Apache-2.0)
import subprocess, sys, json, re, time, os
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers>=4.51", "accelerate", "bitsandbytes"], check=True)
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig

MODEL = "Qwen/Qwen3-14B"
t0 = time.time()
tok = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForCausalLM.from_pretrained(
    MODEL, device_map="auto",
    quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                           bnb_4bit_compute_dtype=torch.float16))
print("loaded in", round(time.time()-t0), "s", flush=True)

def chat(prompt, max_new=3000, temp=0.75):
    msgs = [{"role": "system", "content": "You are an award-winning author of short, gripping, factually careful narrative non-fiction."},
            {"role": "user", "content": prompt}]
    text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    ids = tok(text, return_tensors="pt").to(model.device)
    out = model.generate(**ids, max_new_tokens=max_new, do_sample=True, temperature=temp, top_p=0.9, repetition_penalty=1.05)
    return tok.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True).strip()

def jparse(s):
    m = re.search(r"\{.*\}", s, re.S)
    return json.loads(m.group(0))

BRIEF = """Topic: Victor Lustig, the con man who 'sold' the Eiffel Tower to scrap-metal dealers in Paris in 1925, and later conned Al Capone.
Format: a cinematic MiniBook readable in 7-9 minutes (about 1,600-1,900 words), 8 short chapters.
Rules: only well-documented historical facts; where sources disagree, say "according to most accounts". Invent no quotes attributed to real people except clearly framed reconstructions. No copyrighted text."""

outline = jparse(chat(BRIEF + """
Return ONLY JSON: {"title": str, "subtitle": str, "hook": str (one irresistible sentence),
"chapters": [{"n": int, "title": str, "beats": [str], "image_prompt": str (cinematic 1920s visual scene, no text, no real faces close-up)}],
"facts_to_verify": [str]}""", 2500, 0.6))
print(json.dumps(outline, ensure_ascii=False, indent=1), flush=True)

LANGS = {
 "en": "English. Vivid, punchy, magazine-quality prose.",
 "ar": "Modern Standard Arabic (فصحى معاصرة سلسة). Write natively for Arab readers — NOT a translation: adapt idioms, rhythm and cultural references. Use correct Arabic punctuation.",
}
book = {"outline": outline, "editions": {}}
for code, style in LANGS.items():
    chapters = []
    for ch in outline["chapters"]:
        prev = chapters[-1]["text"][-600:] if chapters else ""
        txt = chat(f"""{BRIEF}
Book: {outline['title']}. Write chapter {ch['n']}/{len(outline['chapters'])} titled "{ch['title']}" in {style}
Beats: {ch['beats']}
Previous chapter ending (for continuity): {prev}
Length: 200-240 words. Short paragraphs. End with a pull that makes the reader turn the page (except the last chapter, which lands the ending).
Return only the chapter text, no heading.""", 1200)
        chapters.append({"n": ch["n"], "title": ch["title"], "text": txt})
        print(code, ch["n"], len(txt.split()), "words", round(time.time()-t0), "s", flush=True)
    meta = jparse(chat(f"""Give the {style.split('.')[0]} title, subtitle, hook and chapter titles for this book, written natively.
Source: {json.dumps({k: outline[k] for k in ['title','subtitle','hook']}, ensure_ascii=False)} chapters: {[c['title'] for c in outline['chapters']]}
Return ONLY JSON {{"title":str,"subtitle":str,"hook":str,"chapter_titles":[str]}}""", 800, 0.5)) if code != "en" else \
        {"title": outline["title"], "subtitle": outline["subtitle"], "hook": outline["hook"], "chapter_titles": [c["title"] for c in outline["chapters"]]}
    for c, t in zip(chapters, meta["chapter_titles"]): c["title"] = t
    book["editions"][code] = {**{k: meta[k] for k in ["title", "subtitle", "hook"]}, "chapters": chapters}
    json.dump(book, open("/kaggle/working/book.json", "w"), ensure_ascii=False, indent=1)

book["generator"] = {"model": MODEL, "license": "Apache-2.0", "seconds": round(time.time()-t0)}
json.dump(book, open("/kaggle/working/book.json", "w"), ensure_ascii=False, indent=1)
print("DONE", round(time.time()-t0), "s")
