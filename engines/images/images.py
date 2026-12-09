# Beta MiniBooks - image engine. SDXL base 1.0 (OpenRAIL++, commercial OK) + Real-ESRGAN x4 (BSD-3) -> 4K masters.
import subprocess, sys, json, glob, os, time
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "diffusers>=0.32", "transformers", "accelerate", "bitsandbytes", "sentencepiece", "protobuf", "spandrel"], check=True)
import torch

from transformers import T5EncoderModel, BitsAndBytesConfig as TBnb
from PIL import Image

SHOTS = [("cover", "Eiffel Tower in 1925 Paris at blue-hour dusk, fog, an elegant man in a dark overcoat and fedora seen from behind on wet cobblestones, gas lamps")] + [(f"ch{i+1}", p) for i, p in enumerate(["1925 Paris cafe terrace at morning, a newspaper on a marble table beside an espresso, the Eiffel Tower blurred in the distance",
       "an opulent 1920s Paris hotel salon with chandeliers and heavy drapes, five men in suits around a table with official papers, seen from a distance",
       "a nervous middle-aged businessman in 1920s suit holding an envelope in a dim corridor, face half in shadow",
       "a 1920s steam train departing a Paris station at night, steam and lamplight",
       "a polished mahogany box with brass fittings on a desk, crisp banknotes emerging from a slot, 1920s American office",
       "a 1920s Chicago office with venetian-blind light, a stack of cash on a desk and a fedora, no faces",
       "knotted white bedsheets hanging from a high window of a 1930s Manhattan stone building at dawn",
       "Alcatraz island in thick fog at dusk, seen from the water, 1940s"])]
out = "/kaggle/working/img"; os.makedirs(out, exist_ok=True)
t0 = time.time()

REPO = "stabilityai/stable-diffusion-xl-base-1.0"
from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler
pipe = StableDiffusionXLPipeline.from_pretrained(REPO, torch_dtype=torch.float16, variant="fp16", use_safetensors=True).to("cuda")
pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True)
getattr(pipe.vae, "enable_slicing", lambda: None)()
NEG = "text, letters, watermark, logo, signature, deformed hands, extra fingers, distorted face, cartoon, anime, illustration, low quality, blurry, oversaturated, modern clothing, cars from after 1940"
print("sdxl loaded", round(time.time()-t0), flush=True)

STYLE = ("cinematic film still, 1920s period drama, anamorphic lens, shallow depth of field, moody chiaroscuro lighting, "
         "rich film grain, Kodak Vision3 color grade, masterful composition, highly detailed, no text, no letters, no watermark")
FIX = {
 "ch1": "close-up of a marble cafe table in 1925 Paris, folded French newspaper and a small espresso cup, soft morning light, background softly blurred Paris rooftops, a single Eiffel Tower far in the distance",
 "ch7": "exterior view looking up at a tall grey 1930s Manhattan stone building at dawn, a rope of knotted white bedsheets hanging down from an open high window along the facade",
}
ONLY = [k for k in FIX]  # set ONLY = [] to render every shot
shots = [(n, FIX.get(n, p)) for n, p in SHOTS if not ONLY or n in ONLY]
for i, (name, prompt) in enumerate(shots):
    g = torch.Generator("cpu").manual_seed(2000 + i)
    img = pipe(prompt=f"{prompt}. {STYLE}", negative_prompt=NEG, height=1344, width=768 if name == "cover" else 1024,
               num_inference_steps=32, guidance_scale=6.0, generator=g).images[0]
    img.save(f"{out}/{name}_base.png")
    print(name, round(time.time()-t0), "s", flush=True)

del pipe; torch.cuda.empty_cache()

# 4x upscale -> ~3072-4096px masters
import urllib.request, spandrel
w = "/kaggle/working/RealESRGAN_x4plus.pth"
urllib.request.urlretrieve("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth", w)
up = spandrel.ModelLoader().load_from_file(w).cuda().half().eval()
import numpy as np
for f in sorted(glob.glob(f"{out}/*_base.png")):
    x = torch.from_numpy(np.array(Image.open(f).convert("RGB"))).permute(2, 0, 1)[None].half().cuda() / 255
    tiles = []
    with torch.no_grad():  # tile vertically to fit T4 memory
        H = x.shape[2]; step = 336
        rows = [up(x[:, :, max(0, r-16):min(H, r+step+16)]) for r in range(0, H, step)]
        parts = []
        for k, (r, y) in enumerate(zip(range(0, H, step), rows)):
            top = (r - max(0, r-16)) * 4
            parts.append(y[:, :, top: top + min(step, H - r) * 4])
        y = torch.cat(parts, 2)
    arr = (y[0].clamp(0, 1).permute(1, 2, 0).float().cpu().numpy() * 255).astype("uint8")
    name = os.path.basename(f).replace("_base.png", "")
    big = Image.fromarray(arr); big.save(f"{out}/{name}_4k.jpg", quality=92)
    web = big.copy(); web.thumbnail((1600, 1600), Image.LANCZOS); web.save(f"{out}/{name}.webp", quality=84)
    print("up", name, big.size, flush=True)
    os.remove(f)
json.dump({"model": REPO, "license": "CreativeML OpenRAIL++-M (commercial use permitted)", "upscaler": "Real-ESRGAN x4plus (BSD-3)", "seconds": round(time.time()-t0)}, open(f"{out}/provenance.json", "w"))
print("DONE", round(time.time()-t0))
