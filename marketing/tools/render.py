"""Render 1080x1920 vertical ads from scripts.json + book images (+ Kokoro voice-over when present).
usage: python3 render.py <slug> <lang> <voicedir> <outfile>"""
import json, sys, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.environ.get("AD_FONTS", "/tmp/claude-0/s/105945819210/scratchpad/fonts")
W, H, FPS = 1080, 1920, 30
COL = {"en": 1, "ar": 2, "fr": 3, "es": 4}
GOLD = (214, 178, 106)
slug, lang, vdir, outf = sys.argv[1:5]
d = json.load(open(f"{ROOT}/marketing/scripts.json"))
lines = d["books"][slug]
book = json.load(open(f"{ROOT}/web/content/books/{slug}/{lang}.json"))
rtl = lang == "ar"
def font(sz, bold=True):
    return ImageFont.truetype(f"{FONTS}/{'NotoNaskhArabic-700' if rtl else 'Playfair-800'}.ttf", sz)
LAT = lambda sz: ImageFont.truetype(f"{FONTS}/Playfair-800.ttf", sz)
def tw(dr, t, f): return dr.textlength(t, font=f, direction="rtl" if rtl else None)
def wrap(dr, text, f, maxw):
    words, rows, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if tw(dr, t, f) <= maxw or not cur: cur = t
        else: rows.append(cur); cur = w
    rows.append(cur); return rows
def centered(dr, rows, f, y, fill, gap=1.28, shadow=True):
    lh = int(f.size * gap)
    for r in rows:
        x = (W - tw(dr, r, f)) / 2
        kw = {"direction": "rtl"} if rtl else {}
        if shadow:
            for dx, dy in ((0, 4), (2, 3)): dr.text((x + dx, y + dy), r, font=f, fill=(0, 0, 0, 200), **kw)
        dr.text((x, y), r, font=f, fill=fill, **kw); y += lh
    return y
def bg(name, path):
    im = Image.open(f"{ROOT}/web/public/books/{slug}/{name}.webp").convert("RGB")
    s = max(W * 2 / im.width, H * 2 / im.height)          # render at 2x for a smooth slow zoom
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    l, t = (im.width - W * 2) // 2, (im.height - H * 2) // 2
    im.crop((l, t, l + W * 2, t + H * 2)).save(path, quality=95)
def overlay(text, path, cta=False):
    o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = Image.new("L", (1, H))
    for yy in range(H):  # top and bottom darkening for legibility
        a = max(0, (yy - H * 0.45) / (H * 0.55)) ** 1.3 * 235 + max(0, (H * 0.14 - yy) / (H * 0.14)) * 150
        g.putpixel((0, yy), int(min(235, a)))
    o.putalpha(g.resize((W, H))); o = Image.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 0)), Image.merge("RGBA", (*Image.new("RGB", (W, H), (8, 6, 4)).split(), o.split()[3])))
    dr = ImageDraw.Draw(o)
    brand = LAT(34); bt = "BETA  MINIBOOKS"
    dr.text(((W - dr.textlength(bt, font=brand)) / 2, 92), bt, font=brand, fill=GOLD + (255,))
    dr.line([(W / 2 - 60, 150), (W / 2 + 60, 150)], fill=GOLD + (200,), width=2)
    if cta:
        f1 = font(84 if not rtl else 80); f2 = font(50 if not rtl else 58)
        rows = wrap(dr, book["title"], f1, W - 150)
        y = 1080 - len(rows) * 50
        y = centered(dr, rows, f1, y, (255, 255, 255, 255))
        dr.line([(W / 2 - 90, y + 30), (W / 2 + 90, y + 30)], fill=GOLD + (255,), width=3)
        parts = [p.strip() for p in text.replace("؟", "؟|").replace(". ", ".|").split("|") if p.strip()]
        y += 80
        for p in parts: y = centered(dr, wrap(dr, p, f2, W - 160), f2, y, GOLD + (255,) if p is parts[-1] else (255, 255, 255, 255)) + 18
        if lang != "ar":
            u = LAT(30); ut = "beta-minibooks.moatasim1111.workers.dev"
        else:
            u = LAT(30); ut = "beta-minibooks.moatasim1111.workers.dev"
        dr.text(((W - dr.textlength(ut, font=u)) / 2, H - 150), ut, font=u, fill=(230, 225, 215, 210))
    else:
        f = font(76 if not rtl else 84)
        rows = wrap(dr, text, f, W - 150)
        y = H - 330 - len(rows) * int(f.size * 1.28)
        centered(dr, rows, f, y, (255, 255, 255, 255))
    o.save(path)
tmp = tempfile.mkdtemp(prefix=f"ad_{slug}_{lang}_")
texts = [l[COL[lang]] for l in lines] + [d["cta"][lang]]
imgs = [l[0] for l in lines] + ["cover"]
voiced = os.path.exists(f"{vdir}/{slug}/{lang}/durations.json")
durs = json.load(open(f"{vdir}/{slug}/{lang}/durations.json")) if voiced else [max(2.4, 1.1 + 0.07 * len(t)) for t in texts]
segs = []
for i, (t, im) in enumerate(zip(texts, imgs)):
    cta = i == len(texts) - 1
    dur = durs[i] + (0.45 if not cta else 1.6)
    n = int(dur * FPS)
    bg(im, f"{tmp}/bg{i}.jpg"); overlay(t, f"{tmp}/ov{i}.png", cta)
    zin = i % 2 == 0
    z = f"min(1+0.10*on/{n},1.10)" if zin else f"max(1.10-0.10*on/{n},1.0)"
    audio = ["-i", f"{vdir}/{slug}/{lang}/line{i}.wav"] if voiced else ["-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono"]
    vf = (f"[0:v]zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS},"
          f"fade=t=in:st=0:d=0.35,fade=t=out:st={dur-0.3:.2f}:d=0.3[b];[b][1:v]overlay=0:0,format=yuv420p[v];"
          f"[2:a]apad,atrim=0:{dur:.2f},aformat=sample_rates=44100:channel_layouts=stereo[a]")
    seg = f"{tmp}/seg{i}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", f"{tmp}/bg{i}.jpg", "-loop", "1", "-i", f"{tmp}/ov{i}.png", *audio,
                    "-filter_complex", vf, "-map", "[v]", "-map", "[a]", "-t", f"{dur:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-c:a", "aac", "-b:a", "160k", seg], check=True)
    segs.append(seg)
open(f"{tmp}/list.txt", "w").write("".join(f"file '{s}'\n" for s in segs))
cat = f"{tmp}/cat.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{tmp}/list.txt", "-c", "copy", cat], check=True)
total = sum(durs) + 0.45 * (len(durs) - 1) + 1.6
# quiet original ambient bed (generated noise + low drone), under the voice
bed = (f"anoisesrc=color=brown:amplitude=0.6:d={total:.2f}:r=44100,lowpass=f=420,volume=0.05[n];"
       f"sine=f=55:d={total:.2f}:r=44100,volume=0.03[s];[n][s]amix=inputs=2,afade=t=in:d=1.5,afade=t=out:st={total-2:.2f}:d=2,aformat=channel_layouts=stereo[bed];"
       f"[0:a]volume=1.0[vo];[vo][bed]amix=inputs=2:duration=first:normalize=0[a]")
os.makedirs(os.path.dirname(outf), exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", cat, "-filter_complex", bed, "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", outf], check=True)
print(outf, round(total, 1), "s", "voiced" if voiced else "captions+ambient")
