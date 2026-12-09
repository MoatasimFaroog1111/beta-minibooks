# Beta MiniBooks - authoring engine v2 (Qwen3-32B, Apache-2.0): grounded on a verified fact sheet + self fact-check
import subprocess, sys, json, re, time
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers>=4.51", "accelerate", "bitsandbytes"], check=True)
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig

MODEL = "Qwen/Qwen3-32B"
FACTS = """VERIFIED FACT SHEET — Victor Lustig (use ONLY these facts; do not add others)
Sources: Smithsonian Magazine; The Mob Museum; Wikipedia; contemporary 1935 press (Papers Past).
1. Born in 1890 (most accounts: January 4) in Austria-Hungary, in a town in Bohemia (most accounts: Hostinné). Spoke several languages. Called himself "Count" Lustig.
2. Early career: worked transatlantic ocean liners, conning wealthy passengers.
3. Paris, 1925: Lustig read a newspaper story about how costly the Eiffel Tower was to maintain and repaint. He posed as a senior French government official (most accounts: deputy director-general of the Ministry of Posts and Telegraphs), with forged government stationery.
4. He invited a handful of scrap-metal dealers to a confidential meeting at a luxury hotel (most accounts: the Hôtel de Crillon), told them the government would secretly sell the tower for scrap, and asked them to keep it quiet to avoid public outcry.
5. He picked one dealer — most accounts name André Poisson — an insecure man eager to join Paris's business elite. When Poisson grew suspicious, Lustig "confessed" that as an official he needed extra money: Poisson read it as a request for a bribe, which convinced him the deal was real. Poisson paid for the tower plus the bribe.
6. Lustig fled to Vienna with the money. Poisson was too humiliated to go to the police. Lustig later returned to Paris to try the same con a second time; this time the target went to the police and Lustig escaped to the United States. (Amounts are uncertain — say "according to most accounts" if mentioning any figure.)
7. USA: he sold the "Rumanian Box", a fake money-printing machine; buyers saw it "print" real banknotes he had planted inside.
8. Al Capone (Chicago): Lustig asked Capone for $50,000, promising to double it in 60 days. He never invested it — he locked it away, then returned all $50,000 to Capone, claiming the deal had failed. Impressed by his "honesty", Capone gave him $5,000. That $5,000 was Lustig's real goal.
9. Counterfeiting: in the 1930s he partnered with a chemist (William Watts) to produce counterfeit U.S. banknotes, circulating large amounts.
10. 1935: arrested in New York by the U.S. Secret Service. Held at the Federal Detention Headquarters in Manhattan, considered escape-proof. On Sept 1, 1935, a day before trial, he escaped using a rope of knotted bedsheets out of a window, posing as a window washer when seen.
11. Recaptured in Pittsburgh about four weeks later. Pleaded guilty: 15 years for counterfeiting plus 5 for the escape. Served time on Alcatraz.
12. Died in 1947 of pneumonia while still in federal custody.
13. A list of "Ten Commandments for Con Men" is popularly attributed to him (e.g. "Be a patient listener", "Never look bored") — attribution is uncertain; present it as "attributed to him".
"""
t0 = time.time()
tok = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForCausalLM.from_pretrained(MODEL, device_map="auto", max_memory={0: "14GiB", 1: "14GiB", "cpu": "24GiB"},
    quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16, bnb_4bit_use_double_quant=True))
print("loaded", MODEL, round(time.time()-t0), "s", flush=True)

SYSTEM = ("You are an award-winning narrative non-fiction author (think David Grann, Erik Larson). "
          "You write concrete, sensory SCENES with specific details from the fact sheet, never vague summary. "
          "Banned: clichés like 'a ghost in a suit', 'sharp as a blade', 'stuff of legend', 'master of', rhetorical questions at every paragraph end, repeating the same idea. "
          "You never state anything that is not in the fact sheet; atmosphere and sensory description are allowed, invented events, numbers, names or quotes are not.")

def chat(prompt, max_new=1500, temp=0.7):
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    ids = tok(text, return_tensors="pt").to(model.device)
    out = model.generate(**ids, max_new_tokens=max_new, do_sample=temp > 0, temperature=temp or None, top_p=0.9, repetition_penalty=1.05)
    return tok.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True).strip()

def jparse(s): return json.loads(re.search(r"\{.*\}", s, re.S).group(0))

PLAN = [  # chapter plan fixed by the editor, mapped to fact numbers
 ("The Newspaper", "Paris 1925: Lustig reads about the tower's maintenance cost; the idea forms; who he is (facts 1-3).", [1,2,3]),
 ("The Secret Meeting", "Forged stationery, the luxury hotel, the scrap dealers, the secrecy (facts 3-4).", [3,4]),
 ("The Perfect Mark", "Why he chose Poisson; Poisson's doubt; the bribe that convinced him (fact 5).", [5]),
 ("Vanished", "Flight to Vienna, Poisson's silence, the audacious return and second attempt, escape to America (fact 6).", [6]),
 ("The Money Machine", "The Rumanian Box trick in America (fact 7).", [7]),
 ("Fifty Thousand Dollars", "The Al Capone con exactly as in fact 8, ending on the $5,000 reveal.", [8]),
 ("The Escape-Proof Prison", "Counterfeiting, arrest, the bedsheet escape (facts 9-10).", [9,10]),
 ("The Last Con", "Recapture, Alcatraz, death in 1947, the 'Ten Commandments' attributed to him; land the ending with resonance (facts 11-13).", [11,12,13]),
]
LANGS = {
 "en": "English. Vivid magazine-quality prose.",
 "ar": "Arabic (فصحى معاصرة سلسة وقوية). Write natively for Arab readers — not a translation. Use correct Arabic punctuation and natural Arabic rhythm.",
}
book = {"facts": FACTS, "editions": {}, "outline": {
    "title": "The Man Who Sold the Eiffel Tower", "subtitle": "The true story of Victor Lustig, history's most audacious con man",
    "hook": "In 1925, a man in a borrowed title sold the Eiffel Tower — and the buyer was too ashamed to tell the police.",
    "cover_prompt": "Eiffel Tower in 1925 Paris at blue-hour dusk, fog, an elegant man in a dark overcoat and fedora seen from behind on wet cobblestones, gas lamps",
    "chapters": []}}
IMG = ["1925 Paris cafe terrace at morning, a newspaper on a marble table beside an espresso, the Eiffel Tower blurred in the distance",
       "an opulent 1920s Paris hotel salon with chandeliers and heavy drapes, five men in suits around a table with official papers, seen from a distance",
       "a nervous middle-aged businessman in 1920s suit holding an envelope in a dim corridor, face half in shadow",
       "a 1920s steam train departing a Paris station at night, steam and lamplight",
       "a polished mahogany box with brass fittings on a desk, crisp banknotes emerging from a slot, 1920s American office",
       "a 1920s Chicago office with venetian-blind light, a stack of cash on a desk and a fedora, no faces",
       "knotted white bedsheets hanging from a high window of a 1930s Manhattan stone building at dawn",
       "Alcatraz island in thick fog at dusk, seen from the water, 1940s"]

def check(text, facts_used):
    r = chat(f"""FACT SHEET:\n{FACTS}\n\nTEXT:\n{text}\n\nList every claim in TEXT about events, people, places, dates, numbers or quotes that is NOT supported by the fact sheet. Atmosphere is fine.
Return ONLY JSON {{"unsupported": [str]}}""", 600, 0)
    try: return jparse(r).get("unsupported", [])
    except Exception: return ["<checker parse error>"]

for code, style in LANGS.items():
    chapters = []
    for i, (title, beats, fx) in enumerate(PLAN, 1):
        prev = chapters[-1]["text"][-500:] if chapters else ""
        base = f"""FACT SHEET:\n{FACTS}\n
Write chapter {i}/8 of the MiniBook "The Man Who Sold the Eiffel Tower" in {style}
Chapter: "{title}". Content: {beats}
Previous chapter ended: {prev}
Length: 230-280 words ({'Arabic words' if code=='ar' else 'words'}). 4-6 short paragraphs separated by blank lines. Open in a scene. {'End with a single line that pulls the reader onward.' if i<8 else 'Land the ending with a resonant final line.'}
Return only the chapter text, no heading."""
        best = None
        for attempt in range(3):
            txt = chat(base + (f"\nAVOID these unsupported claims from your previous draft: {best[1]}" if best else ""))
            bad = check(txt, fx)
            if best is None or len(bad) < len(best[1]): best = (txt, bad)
            print(code, i, "attempt", attempt, "unsupported:", len(bad), round(time.time()-t0), "s", flush=True)
            if not bad: break
        chapters.append({"n": i, "title": title, "text": best[0], "qa_unsupported": best[1]})
    if code == "en":
        meta = {"title": book["outline"]["title"], "subtitle": book["outline"]["subtitle"], "hook": book["outline"]["hook"], "chapter_titles": [p[0] for p in PLAN]}
    else:
        meta = jparse(chat(f"""Write natively in {style} a gripping book title, subtitle, a one-sentence hook, and 8 chapter titles for this book.
English reference: {json.dumps({k: book['outline'][k] for k in ['title','subtitle','hook']})} chapters: {[p[0] for p in PLAN]}
Return ONLY JSON {{"title":str,"subtitle":str,"hook":str,"chapter_titles":[str]}}""", 600, 0.4))
    for c, t in zip(chapters, meta["chapter_titles"]): c["title"] = t
    book["editions"][code] = {k: meta[k] for k in ["title", "subtitle", "hook"]} | {"chapters": chapters}
    json.dump(book, open("/kaggle/working/book.json", "w"), ensure_ascii=False, indent=1)

book["outline"]["chapters"] = [{"n": i+1, "title": p[0], "image_prompt": IMG[i]} for i, p in enumerate(PLAN)]
book["generator"] = {"model": MODEL, "license": "Apache-2.0", "seconds": round(time.time()-t0)}
json.dump(book, open("/kaggle/working/book.json", "w"), ensure_ascii=False, indent=1)
print("DONE", round(time.time()-t0), "s")
