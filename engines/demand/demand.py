"""Beta MiniBooks demand engine (phase 02).

Scores candidate true stories by measured reader interest in the four target languages,
using Wikimedia pageview statistics (public, free): last-90-day views per language,
30-day trend vs the previous 90 days, and whether each language has an article
(a proxy for local familiarity and for source material to fact-check against).
Writes data/demand/<date>.json and a readable report.

Usage: python demand.py [--date YYYY-MM-DD]
"""
import json, math, sys, time, datetime as dt, urllib.parse, urllib.request, pathlib

UA = "BetaMiniBooks-demand-engine/0.1 (topic research; non-commercial pageview reads)"
LANGS = {"en": 0.35, "ar": 0.25, "fr": 0.20, "es": 0.20}   # weight of each market in the score
ROOT = pathlib.Path(__file__).resolve().parents[2]

def get(url):
    for a in range(6):
        try:
            time.sleep(0.25)   # stay well under Wikimedia's rate limits
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(float(e.headers.get("Retry-After") or 0) or 3 * 2 ** a)
        except Exception:
            time.sleep(2 ** a)
    return None

def langlinks(titles):
    out = {}
    for i in range(0, len(titles), 1):   # one title per call: lllimit is shared across a batch
        q = urllib.parse.urlencode({"action": "query", "titles": "|".join(titles[i:i+1]), "prop": "langlinks",
                                    "lllimit": "max", "redirects": 1, "format": "json", "formatversion": 2})
        d = get("https://en.wikipedia.org/w/api.php?" + q)
        alias = {r["from"]: r["to"] for r in d["query"].get("redirects", [])} | {n["from"]: n["to"] for n in d["query"].get("normalized", [])}
        pages = {p["title"]: p for p in d["query"]["pages"]}
        for t in titles[i:i+1]:
            p = pages.get(alias.get(t, t), {})
            ll = {x["lang"]: x["title"] for x in p.get("langlinks", []) if x["lang"] in LANGS}
            ll["en"] = p.get("title", t) if not p.get("missing") else None
            out[t] = ll
    return out

def views(lang, title, start, end):
    t = urllib.parse.quote(title.replace(" ", "_"), safe="")
    d = get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{lang}.wikipedia/all-access/user/{t}/daily/{start:%Y%m%d}/{end:%Y%m%d}")
    return [x["views"] for x in (d or {}).get("items", [])]

def trending_now(lang, day, n_days=7):
    """Titles in the daily top-1000 of a wiki over the last n_days (what readers are clicking right now)."""
    seen = {}
    for k in range(n_days):
        d = day - dt.timedelta(days=k)
        r = get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/{lang}.wikipedia/all-access/{d:%Y/%m/%d}")
        for a in ((r or {}).get("items") or [{}])[0].get("articles", []):
            seen[a["article"].replace("_", " ")] = seen.get(a["article"].replace("_", " "), 0) + a["views"]
    return seen

def main():
    day = dt.date.fromisoformat(sys.argv[sys.argv.index("--date") + 1]) if "--date" in sys.argv else dt.date.today() - dt.timedelta(days=1)
    start = day - dt.timedelta(days=119)
    pool = json.load(open(pathlib.Path(__file__).with_name("candidates.json")))["pool"]
    links = langlinks([c["title"] for c in pool])
    hot = {l: trending_now(l, day) for l in LANGS}
    rows = []
    for c in pool:
        ll = links.get(c["title"], {}); m = {}
        for l in LANGS:
            if not ll.get(l): m[l] = {"article": None, "v90": 0, "trend": None, "hot": False}; continue
            v = views(l, ll[l], start, day); last30, prev90 = sum(v[-30:]), sum(v[:-30])
            trend = (last30 / 30) / (prev90 / max(1, len(v) - 30)) if prev90 else None
            m[l] = {"article": ll[l], "v90": sum(v[-90:]), "trend": round(trend, 2) if trend else None, "hot": ll[l] in hot[l]}
            time.sleep(0.05)
        demand = sum(w * math.log10(1 + m[l]["v90"]) for l, w in LANGS.items())
        coverage = sum(1 for l in LANGS if m[l]["article"])
        trends = [m[l]["trend"] for l in LANGS if m[l]["trend"]]
        momentum = max(-0.5, min(0.5, math.log2(sum(trends) / len(trends)))) if trends else 0
        score = demand + 0.6 * momentum - 0.8 * (len(LANGS) - coverage) - (0.5 if c.get("note") else 0) + (0.3 if any(m[l]["hot"] for l in LANGS) else 0)
        rows.append({**c, "score": round(score, 3), "demand": round(demand, 3), "momentum": round(momentum, 3), "coverage": coverage, "langs": m})
    rows.sort(key=lambda r: -r["score"])
    out = {"date": str(day), "window": [str(start), str(day)], "method": __doc__.strip().splitlines()[2:6], "weights": LANGS, "ranking": rows}
    dest = ROOT / "data" / "demand"; dest.mkdir(parents=True, exist_ok=True)
    (dest / f"{day}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    lines = [f"# Demand ranking — {day}", "", "| # | Topic | Score | EN 90d | AR 90d | FR 90d | ES 90d | Trend | Note |", "|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        L = r["langs"]; tr = [L[l]["trend"] for l in LANGS if L[l]["trend"]]
        lines.append(f"| {i} | {r['title']}{' ✅' if r.get('published') else ''} | {r['score']} | " + " | ".join(f"{L[l]['v90']:,}" if L[l]['article'] else "—" for l in LANGS)
                     + f" | {round(sum(tr)/len(tr),2) if tr else '—'}{' 🔥' if any(L[l]['hot'] for l in LANGS) else ''} | {r.get('note','')} |")
    (dest / f"{day}.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:22]))

if __name__ == "__main__":
    main()
