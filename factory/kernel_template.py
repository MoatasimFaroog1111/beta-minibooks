# Beta MiniBooks factory kernel: one book, all stages, on one Kaggle T4x2 session.
# Stages: EN authoring (Qwen3-32B, fact-sheet grounded + self-check) -> FR/ES localization (Qwen3-32B, paragraph by paragraph)
#         -> AR localization (ALLaM-7B, paragraph by paragraph) -> images (SDXL + Real-ESRGAN 4K).
import subprocess, sys, json, re, time, os, gc, glob
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers>=4.51", "accelerate", "bitsandbytes",
                "diffusers>=0.32", "sentencepiece", "protobuf", "spandrel"], check=True)
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
SPEC = json.loads(r"""__SPEC__""")
STAGES = __STAGES__
W = "/kaggle/working"; t0 = time.time()
book = {"slug": SPEC["slug"], "editions": {}, "qa": {}, "generator": {}}
def save(): json.dump(book, open(f"{W}/book.json", "w"), ensure_ascii=False, indent=1)
def log(*a): print(*a, round(time.time() - t0), "s", flush=True)
FACTS = SPEC["facts"]; N = len(SPEC["plan"])

# ---------- Qwen3-32B: EN authoring + FR/ES ----------
if {"en", "fr", "es"} & set(STAGES):
    MODEL = "Qwen/Qwen3-32B"
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForCausalLM.from_pretrained(MODEL, device_map="auto", max_memory={0: "14GiB", 1: "14GiB", "cpu": "24GiB"},
        quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16, bnb_4bit_use_double_quant=True))
    log("qwen loaded")
    def chat(system, prompt, max_new, temp):
        text = tok.apply_chat_template([{"role": "system", "content": system}, {"role": "user", "content": prompt}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
        enc = tok(text, return_tensors="pt").to(model.device)
        out = model.generate(**enc, max_new_tokens=max_new, do_sample=temp > 0, temperature=temp or None, top_p=0.9, repetition_penalty=1.05)
        return tok.decode(out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()
    AUTHOR = ("You are an award-winning narrative non-fiction author (think David Grann, Erik Larson). You write concrete, sensory SCENES, never vague summary. "
              "Banned: clichés ('stuff of legend', 'master of', 'a ghost in a suit'), rhetorical questions at paragraph ends, repeating an idea. "
              "You never state anything not in the fact sheet: atmosphere is allowed; invented events, numbers, names, dialogue or quotes are not. "
              "The book is family-friendly for readers of all cultures and faiths: no sexual or suggestive content, no descriptions of bodies, dances or romance beyond a plain mention, no profanity, and never mock any religion.")
    if "en" in STAGES:
        chapters = []
        for i, ch in enumerate(SPEC["plan"], 1):
            prev = chapters[-1]["text"][-500:] if chapters else ""
            base = f"""FACT SHEET:\n{FACTS}\n\nWrite chapter {i}/{N} of the MiniBook "{SPEC['title']}" in English, vivid magazine-quality prose.
Chapter: "{ch['title']}". Content (use only facts {ch['facts']}): {ch['beats']}
Previous chapter ended: {prev}
Length: 170-230 words. 3-5 short paragraphs separated by blank lines. Open in a scene. Do not cover events that belong to other chapters.
{'End with a single line that pulls the reader onward.' if i < N else 'Land the ending with a resonant final line.'}
Return only the chapter text, no heading."""
            best = None
            for attempt in range(2):
                txt = chat(AUTHOR, base + (f"\nAVOID these unsupported claims from your previous draft: {best[1]}" if best else ""), 700, 0.7)
                r = chat("You are a strict fact-checker.", f"FACT SHEET:\n{FACTS}\n\nTEXT:\n{txt}\n\nList every claim in TEXT about events, people, places, dates, numbers, dialogue or quotes NOT supported by the fact sheet. Atmosphere is fine.\nReturn ONLY JSON {{\"unsupported\": [str]}}", 500, 0)
                try: bad = json.loads(re.search(r"\{.*\}", r, re.S).group(0)).get("unsupported", [])
                except Exception: bad = ["<checker parse error>"]
                if best is None or len(bad) < len(best[1]): best = (txt, bad)
                log("en", i, "attempt", attempt, "unsupported", len(bad))
                if not bad: break
            chapters.append({"n": i, "title": ch["title"], "text": best[0], "qa_unsupported": best[1]})
        book["editions"]["en"] = {"title": SPEC["title"], "subtitle": SPEC["subtitle"], "hook": SPEC["hook"], "chapters": chapters}
        save()
    else:
        book["editions"]["en"] = SPEC["en_edition"]
    EN = book["editions"]["en"]
    NAMES = SPEC.get("names", {})
    BAD = re.compile(r"[Ѐ-ӿ؀-ۿ一-鿿぀-ヿ]")
    TR = "You are a literary translator and native-level editor. You localize English narrative nonfiction into natural, elegant, cinematic prose. You never add facts, names, numbers, events or explanations."
    for lang, name in (("fr", "French"), ("es", "Spanish")):
        if lang not in STAGES: continue
        def para(src, ctx):
            best = None; sw = len(src.split())
            for a in range(4):
                t = chat(TR, f"""Proper names in {name} (use exactly): {NAMES.get(lang, '')}
Previous paragraph (context only, do not repeat): {ctx}

Rewrite this English paragraph in {name}, as if originally written in {name} by a fine stylist. One paragraph only, same meaning and roughly the same length. Do not add or drop any fact, event, name or number. Do not continue the story. Output only the {name} paragraph.

Paragraph: {src}""", int(sw * 3) + 60, 0.5 if a < 2 else 0.3).replace("\n", " ").strip().strip('"«» ')
                w = len(t.split())
                if not BAD.search(t) and 0.75 * sw <= w <= 1.7 * sw + 8: return t, True
                if best is None or abs(w - sw) < abs(len(best.split()) - sw): best = t
            return best, False
        ed = {"chapters": []}
        for c in EN["chapters"]:
            out, flags, ctx = [], [], "(start of chapter)"
            for s in [x.strip() for x in c["text"].split("\n") if x.strip()]:
                t, f = para(s, ctx); out.append(t); flags.append(f); ctx = t
            title = chat(TR, f"Translate this chapter title into {name}, short and evocative (2-5 words). Output only the title: {c['title']}", 30, 0.3).split("\n")[0].strip().strip('"«» ')
            ed["chapters"].append({"n": c["n"], "title": title, "text": "\n\n".join(out), "para_flags": flags})
        for k, lim in (("title", 30), ("subtitle", 60), ("hook", 90)):
            ed[k] = chat(TR, f"Translate into natural {name} without adding anything. Output only the translation: {EN[k]}", lim, 0.3).split("\n")[0].strip().strip('"«» ')
        book["editions"][lang] = ed; save(); log(lang, "done")
    book["generator"]["text"] = {"model": MODEL, "license": "Apache-2.0"}
    del model; gc.collect(); torch.cuda.empty_cache()

# ---------- ALLaM-7B: Arabic ----------
if "ar" in STAGES:
    EN = book["editions"]["en"]
    MODEL = "humain-ai/ALLaM-7B-Instruct-preview"
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.float16, device_map="auto")
    log("allam loaded")
    SYS = ("أنت كاتب عربي محترف تكتب قصصًا وثائقية بأسلوب سينمائي مشوّق بالعربية الفصحى المعاصرة السلسة. "
           "تكتب للقارئ العربي مباشرة، لا تترجم حرفيًا. لا تضف أي حدث أو رقم أو اسم أو اقتباس غير موجود في النص الإنجليزي المصدر. "
           "راعِ ذوق القارئ العربي المحافظ دون تغيير الحقائق: لا تذكر أسماء المشروبات الكحولية بل قل (مشروبًا)، وإن كانت حمولة أو مادة فقل (كحولًا صناعيًا)، ولا تصف الأجساد أو الرقص أو الغرام، ولا تستخدم ألفاظًا خادشة، واحترم الأديان كلها.")
    def chat(p, max_new, temp):
        enc = tok.apply_chat_template([{"role": "system", "content": SYS}, {"role": "user", "content": p}], add_generation_prompt=True, return_tensors="pt", return_dict=True).to(model.device)
        out = model.generate(**enc, max_new_tokens=max_new, do_sample=True, temperature=temp, top_p=0.9, repetition_penalty=1.1)
        return tok.decode(out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()
    BADA = re.compile(r"[A-Za-zЀ-ӿ一-鿿぀-ヿ]")
    def para(src, ctx):
        best = None; sw = len(src.split())
        for a in range(5):
            t = chat(f"""أسماء الأعلام بالعربية (بهذه الصيغة حرفيًا): {SPEC.get('names', {}).get('ar', '')}
سياق الفقرة السابقة (لا تكرره): {ctx}

أعد كتابة الفقرة الإنجليزية التالية بالعربية الفصحى المعاصرة بأسلوب أدبي سينمائي، كأنها كُتبت بالعربية أصلًا.
قواعد صارمة: فقرة واحدة فقط بنفس المعنى والطول تقريبًا. لا تضف أي حدث أو اسم أو رقم أو تفسير أو خاتمة. لا تكتب ما يحدث بعدها. لا حروف لاتينية. أعد الفقرة العربية فقط.

الفقرة: {src}""", int(sw * 4) + 40, 0.5 if a < 3 else 0.3).replace("\n", " ").strip().strip('"«»')
            w = len(t.split())
            if not BADA.search(t) and 0.55 * sw <= w <= 1.5 * sw + 8: return t, True
            if best is None or abs(w - sw) < abs(len(best.split()) - sw): best = t
        return best, False
    ed = {"chapters": []}
    for c in EN["chapters"]:
        out, flags, ctx = [], [], "(بداية الفصل)"
        for s in [x.strip() for x in c["text"].split("\n") if x.strip()]:
            t, f = para(s, ctx); out.append(t); flags.append(f); ctx = t
        title = chat(f"ترجم عنوان الفصل التالي إلى عنوان عربي قصير وجذاب (كلمتان إلى خمس كلمات)، أعد العنوان فقط: {c['title']}", 40, 0.3).split("\n")[0].strip().strip('"«»')
        ed["chapters"].append({"n": c["n"], "title": title, "text": "\n\n".join(out), "para_flags": flags})
    for k, lim in (("title", 30), ("subtitle", 60), ("hook", 90)):
        ed[k] = chat(f"أعد كتابة النص التالي بالعربية الفصحى بأسلوب جذاب دون إضافة معلومات، أعد النص فقط: {EN[k]}", lim, 0.3).split("\n")[0].strip().strip('"«»')
    book["editions"]["ar"] = ed; book["generator"]["ar"] = {"model": MODEL, "license": "Apache-2.0"}; save(); log("ar done")
    del model; gc.collect(); torch.cuda.empty_cache()

# ---------- Images: SDXL + Real-ESRGAN ----------
if "img" in STAGES:
    from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler
    from PIL import Image
    import numpy as np, urllib.request, spandrel
    out = f"{W}/img"; os.makedirs(out, exist_ok=True)
    pipe = StableDiffusionXLPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, variant="fp16", use_safetensors=True).to("cuda")
    pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True)
    getattr(pipe.vae, "enable_slicing", lambda: None)()
    NEG = "text, letters, watermark, logo, signature, deformed hands, extra fingers, distorted face, cartoon, anime, illustration, low quality, blurry, oversaturated, " + SPEC.get("img_negative", "")
    STYLE = f"cinematic film still, {SPEC['era']} period drama, anamorphic lens, shallow depth of field, moody chiaroscuro lighting, rich film grain, Kodak Vision3 color grade, masterful composition, highly detailed, no text, no letters, no watermark"
    shots = [("cover", SPEC["cover_prompt"])] + [(f"ch{i}", c["image"]) for i, c in enumerate(SPEC["plan"], 1)]
    only = SPEC.get("img_only") or []
    for k, (name, prompt) in enumerate(shots):
        if only and name not in only: continue
        g = torch.Generator("cpu").manual_seed(SPEC.get("seed", 2000) + k)
        pipe(prompt=f"{prompt}. {STYLE}", negative_prompt=NEG, height=1344, width=768 if name == "cover" else 1024,
             num_inference_steps=32, guidance_scale=6.0, generator=g).images[0].save(f"{out}/{name}_base.png")
        log("img", name)
    del pipe; gc.collect(); torch.cuda.empty_cache()
    wt = f"{W}/RealESRGAN_x4plus.pth"
    urllib.request.urlretrieve("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth", wt)
    up = spandrel.ModelLoader().load_from_file(wt).cuda().half().eval()
    for f in sorted(glob.glob(f"{out}/*_base.png")):
        x = torch.from_numpy(np.array(Image.open(f).convert("RGB"))).permute(2, 0, 1)[None].half().cuda() / 255
        with torch.no_grad():
            H = x.shape[2]; step = 336; parts = []
            for r in range(0, H, step):
                y = up(x[:, :, max(0, r - 16):min(H, r + step + 16)]); top = (r - max(0, r - 16)) * 4
                parts.append(y[:, :, top: top + min(step, H - r) * 4])
            y = torch.cat(parts, 2)
        big = Image.fromarray((y[0].clamp(0, 1).permute(1, 2, 0).float().cpu().numpy() * 255).astype("uint8"))
        name = os.path.basename(f).replace("_base.png", "")
        big.save(f"{out}/{name}_4k.jpg", quality=92)
        web = big.copy(); web.thumbnail((1600, 1600), Image.LANCZOS); web.save(f"{out}/{name}.webp", quality=84)
        os.remove(f)
    os.remove(wt)
    book["generator"]["images"] = {"model": "stabilityai/stable-diffusion-xl-base-1.0", "license": "CreativeML OpenRAIL++-M (commercial use permitted)", "upscaler": "Real-ESRGAN x4plus (BSD-3)"}
    log("images done")
book["generator"]["seconds"] = round(time.time() - t0); save(); log("DONE")
