# Build a 1080x1920 vertical ad: Ken Burns on book images + captions + voiceover. Usage: make_ad.py spec.json img_dir work_dir out.mp4
import json, sys, subprocess, os, textwrap
spec = json.load(open(sys.argv[1])); IMG, W, OUT = sys.argv[2], sys.argv[3], sys.argv[4]
durs = json.load(open(f"{W}/durations.json"))
FONT = spec.get("font", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf")
FPS = 30; segs = []
for i, (line, d) in enumerate(zip(spec["lines"], durs)):
    n = int(d * FPS) + 1
    zin = i % 2 == 0
    z = f"min(1.0+0.12*on/{n},1.12)" if zin else f"max(1.12-0.12*on/{n},1.0)"
    cap = "\n".join(sum((textwrap.wrap(part, 22) for part in line["caption"].split("|")), [])).replace("'", "’").replace(":", "\\:")
    open(f"{W}/cap{i}.txt", "w").write(cap)
    vf = (f"scale=2160:-2,crop=min(iw\\,ih*9/16):ih,scale=2160:3840,"
          f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps={FPS},"
          f"eq=contrast=1.05:saturation=0.95,vignette=PI/5,"
          f"drawtext=fontfile={FONT}:textfile={W}/cap{i}.txt:fontsize=68:fontcolor=0xF4ECDD:line_spacing=18:"
          f"box=1:boxcolor=0x0B0A09@0.55:boxborderw=28:x=(w-text_w)/2:y=h*0.70:"
          f"alpha='if(lt(t,0.25),t/0.25,1)'")
    seg = f"{W}/seg{i}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", f"{IMG}/{line['image']}.webp", "-i", f"{W}/line{i}.wav",
                    "-vf", vf, "-t", f"{d:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "20",
                    "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest", seg], check=True)
    segs.append(seg)
open(f"{W}/list.txt", "w").write("".join(f"file '{s}'\n" for s in segs))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{W}/list.txt",
                "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", OUT], check=True)
print("ok", OUT)
