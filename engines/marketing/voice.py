# Kokoro-82M (Apache-2.0) voiceover. Usage: python voice.py <script.json> <out_dir>
import json, sys, soundfile as sf, numpy as np
from kokoro import KPipeline
spec = json.load(open(sys.argv[1])); out = sys.argv[2]
pipe = KPipeline(lang_code=spec.get("lang_code", "a"))
durs = []
for i, line in enumerate(spec["lines"]):
    audio = np.concatenate([a.numpy() if hasattr(a, "numpy") else a for _, _, a in pipe(line["say"], voice=spec.get("voice", "am_michael"), speed=spec.get("speed", 0.95))])
    audio = np.concatenate([audio, np.zeros(int(24000 * line.get("pause", 0.35)))])
    sf.write(f"{out}/line{i}.wav", audio, 24000); durs.append(len(audio) / 24000)
json.dump(durs, open(f"{out}/durations.json", "w")); print("durations", [round(d, 2) for d in durs])
