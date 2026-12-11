"""Voice-over for the ads with Kokoro-82M (Apache-2.0). EN/FR/ES only: no commercially licensed Arabic voice yet.
usage: python tts.py <scripts.json> <outdir>   -> <outdir>/<slug>/<lang>/lineN.wav + durations.json"""
import json, sys, os
import numpy as np, soundfile as sf
from kokoro import KPipeline
VOICES = {"en": ("a", "am_michael"), "fr": ("f", "ff_siwis"), "es": ("e", "em_alex")}
COL = {"en": 1, "ar": 2, "fr": 3, "es": 4}
d = json.load(open(sys.argv[1])); out = sys.argv[2]
for lang, (code, voice) in VOICES.items():
    pipe = KPipeline(lang_code=code)
    for slug, lines in d["books"].items():
        o = f"{out}/{slug}/{lang}"; os.makedirs(o, exist_ok=True)
        if os.path.exists(f"{o}/durations.json"): continue
        texts = [l[COL[lang]] for l in lines] + [d["cta"][lang]]
        dur = []
        for i, t in enumerate(texts):
            a = np.concatenate([x.audio.numpy() for x in pipe(t, voice=voice, speed=0.95)])
            sf.write(f"{o}/line{i}.wav", a, 24000); dur.append(len(a) / 24000)
        json.dump(dur, open(f"{o}/durations.json", "w")); print(slug, lang, round(sum(dur), 1), flush=True)
