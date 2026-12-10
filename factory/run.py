"""Beta MiniBooks production factory (phase 07): queues one Kaggle kernel per book, at most
MAX_GPU at a time, downloads finished outputs and resumes from where it stopped.

  python run.py auto            # run the whole queue until every spec has an output
  python run.py push <slug> [stages]   python run.py pull <slug>   python run.py status
State lives in factory/out/<slug>/ (presence of book.json = done) and factory/state.json.
"""
import json, subprocess, sys, time, pathlib, shutil, datetime as dt
HERE = pathlib.Path(__file__).resolve().parent
USER, MAX_GPU = "moatasim1111", 2
ALL = ["en", "fr", "es", "ar", "img"]
def kid(slug): return f"{USER}/bmb-{slug}"
def sh(*a): return subprocess.run(a, capture_output=True, text=True)
def state(): return json.loads((HERE / "state.json").read_text()) if (HERE / "state.json").exists() else {}
def put(s): (HERE / "state.json").write_text(json.dumps(s, indent=1))
def note(msg): print(dt.datetime.utcnow().strftime("%H:%M"), msg, flush=True)

def push(slug, stages=None):
    spec = json.loads((HERE / "specs" / f"{slug}.json").read_text())
    d = HERE / "build" / slug; d.mkdir(parents=True, exist_ok=True)
    code = (HERE / "kernel_template.py").read_text().replace("__SPEC__", json.dumps(spec, ensure_ascii=False)).replace("__STAGES__", json.dumps(stages or ALL))
    (d / "factory.py").write_text(code)
    (d / "kernel-metadata.json").write_text(json.dumps({"id": kid(slug), "title": f"bmb-{slug}", "code_file": "factory.py", "language": "python",
        "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True, "machine_shape": "NvidiaTeslaT4",
        "dataset_sources": [], "competition_sources": [], "kernel_sources": []}))
    r = sh("kaggle", "kernels", "push", "-p", str(d)); ok = "successfully pushed" in r.stdout
    note(f"push {slug} {'ok' if ok else 'FAILED: ' + (r.stdout + r.stderr).strip()[-200:]}"); return ok

def status(slug):
    out = sh("kaggle", "kernels", "status", kid(slug)).stdout
    for s in ("COMPLETE", "ERROR", "CANCEL", "RUNNING", "QUEUED"):
        if s in out: return s
    return "UNKNOWN"

def pull(slug):
    d = HERE / "out" / slug; tmp = HERE / "out" / f".{slug}.tmp"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
    sh("kaggle", "kernels", "output", kid(slug), "-p", str(tmp))
    if (tmp / "book.json").exists():
        shutil.rmtree(d, ignore_errors=True); tmp.rename(d); note(f"pulled {slug}"); return True
    note(f"pull {slug}: no book.json"); return False

def rework_jobs():
    """factory/rework.json: [{"slug","stages","tag"}] — editor-requested reruns (e.g. re-translate from approved English).
    They take priority over new books; output lands in out/<slug>/<tag>/."""
    p = HERE / "rework.json"
    return json.loads(p.read_text()) if p.exists() else []

def pull_to(slug, dest):
    tmp = HERE / "out" / f".{slug}.rw.tmp"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
    sh("kaggle", "kernels", "output", kid(slug), "-p", str(tmp))
    if (tmp / "book.json").exists():
        shutil.rmtree(dest, ignore_errors=True); dest.parent.mkdir(parents=True, exist_ok=True); tmp.rename(dest); note(f"pulled rework {dest.relative_to(HERE)}"); return True
    note(f"pull rework {slug}: no book.json"); return False

def auto(once=False):
    while True:
        st = state(); busy = []
        for j in rework_jobs():
            key, dest = f"{j['slug']}@{j['tag']}", HERE / "out" / j["slug"] / j["tag"]
            if (dest / "book.json").exists(): continue
            r = st.get(key, {})
            if r.get("pushed"):
                v = status(j["slug"])
                if v == "COMPLETE": pull_to(j["slug"], dest) or r.update(failed=r.get("failed", 0) + 1, pushed=False)
                elif v in ("ERROR", "CANCEL"): note(f"{key} {v}"); r.update(failed=r.get("failed", 0) + 1, pushed=False)
                else: busy.append(key)
                st[key] = r
            elif r.get("failed", 0) < 2:   # Kaggle itself refuses a push beyond its GPU limit
                if push(j["slug"], j["stages"]): st[key] = {**r, "pushed": True, "at": dt.datetime.utcnow().isoformat()}; busy.append(key)
        put(st)
        specs = sorted(p.stem for p in (HERE / "specs").glob("*.json"))   # re-read: specs can be added while it runs
        st = state(); todo = [s for s in specs if not (HERE / "out" / s / "book.json").exists()]
        if not todo:
            if (HERE / "QUEUE_OPEN").exists() or busy or any(not (HERE / "out" / j["slug"] / j["tag"] / "book.json").exists() for j in rework_jobs()):
                if once: return
                time.sleep(180); continue   # more specs still being written
            note("ALL DONE"); return
        running = list(busy)
        for s in todo:
            if st.get(s, {}).get("pushed"):
                v = status(s)
                if v == "COMPLETE": pull(s) or st[s].update(failed=st[s].get("failed", 0) + 1, pushed=False)
                elif v in ("ERROR", "CANCEL"): note(f"{s} {v}"); st[s].update(failed=st[s].get("failed", 0) + 1, pushed=False)
                else: running.append(s)
        for s in todo:
            if len(running) >= MAX_GPU: break
            if s in running or st.get(s, {}).get("failed", 0) >= 2 or (HERE / "out" / s / "book.json").exists(): continue
            if push(s): st[s] = {**st.get(s, {}), "pushed": True, "at": dt.datetime.utcnow().isoformat()}; running.append(s)
        put(st)
        if not running and all(st.get(s, {}).get("failed", 0) >= 2 for s in todo if not (HERE / "out" / s / "book.json").exists()):
            note("stopped: remaining books failed twice"); return
        if once: return
        time.sleep(180)

if __name__ == "__main__":
    a = sys.argv[1:]
    {"auto": lambda: auto(), "tick": lambda: auto(once=True), "push": lambda: push(a[1], a[2].split(",") if len(a) > 2 else None),
     "pull": lambda: pull(a[1]), "status": lambda: [print(s.stem, status(s.stem)) for s in sorted((HERE / "specs").glob("*.json"))]}[a[0]]()
