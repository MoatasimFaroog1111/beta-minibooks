"""Publish an editor-approved factory book to the site: python factory/publish.py <slug>
English + images from out/<slug>/ ; FR/ES/AR from out/<slug>/tr/ (rework after English approval)."""
import json, sys, shutil, pathlib
R = pathlib.Path(__file__).resolve().parents[1]; slug = sys.argv[1]
out = R / "factory" / "out" / slug; spec = json.loads((R / "factory" / "specs" / f"{slug}.json").read_text())
base = json.loads((out / "book.json").read_text()); tr = json.loads((out / "tr" / "book.json").read_text())
img = out / "tr" / "img" if (out / "tr" / "img").exists() else out / "img"
pub = R / "web" / "public" / "books" / slug; pub.mkdir(parents=True, exist_ok=True)
for f in (out / "img").glob("*.webp"): shutil.copy(f, pub / f.name)
if (out / "tr" / "img").exists():
    for f in (out / "tr" / "img").glob("*.webp"): shutil.copy(f, pub / f.name)   # redone images override
gen = {**base.get("generator", {}), **{k: v for k, v in tr.get("generator", {}).items() if k != "seconds"}}
(pub / "provenance.json").write_text(json.dumps(gen.get("images", {}), indent=1))
cdir = R / "web" / "content" / "books" / slug; cdir.mkdir(parents=True, exist_ok=True)
for lang in ("en", "fr", "es", "ar"):
    edited_ar = lang == "ar" and "ar_edition" in spec   # Arabic written by the editor from the approved English
    e = base["editions"]["en"] if lang == "en" else spec["ar_edition"] if edited_ar else tr["editions"][lang]
    chs = [{"n": i, "title": c["title"], "text": c["text"].strip(), "image": f"/books/{slug}/ch{i}.webp"} for i, c in enumerate(e["chapters"], 1)]
    doc = {"title": e["title"], "subtitle": e.get("subtitle", ""), "hook": e.get("hook", ""), "cover": f"/books/{slug}/cover.webp", "chapters": chs,
           "provenance": {"author_model": "Qwen/Qwen3-32B (Apache-2.0)", "translation_model": None if lang == "en" else
                          ("editor-written from the approved English" if edited_ar else "humain-ai/ALLaM-7B-Instruct-preview (Apache-2.0)" if lang == "ar" else "Qwen/Qwen3-32B (Apache-2.0)"),
                          "images": "SDXL base 1.0 (OpenRAIL++)", "factsheet": f"factory/specs/{slug}.json",
                          "editor": f"editorial review, see editorial/{slug}-{'en' if lang == 'en' else 'tr'}.json"}}
    (cdir / f"{lang}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1))
print("published", slug, [p.name for p in cdir.iterdir()], len(list(pub.glob('*.webp'))), "images")
