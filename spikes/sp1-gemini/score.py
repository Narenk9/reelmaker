"""SP1 step 3: compare each run with the owner's list (private file, written before any AI output)."""
import json, re, sys
from pathlib import Path
import numpy as np
own = []
for line in Path("/media/best-moments.txt").read_text(encoding="utf-8", errors="replace").splitlines():
    m = re.match(r"\s*(\S+?)\.(mp4|mov|jpg|jpeg|heic)\s*(.*)", line, re.I)
    if not m: continue
    t = re.match(r"(\d+):(\d+)\s*(?:-|to)\s*(\d+):(\d+)", m[3]); a, b = (int(t[1]) * 60 + int(t[2]), int(t[3]) * 60 + int(t[4])) if t else (None, None)
    own.append((m[1], a, b, m[3][:60]))
print(len(own), "owner moments;", sum(a is not None for _, a, *_ in own), "in clips")
runs = {}
for f in sorted(Path("/out/sp1").glob("run-*.json")):
    r = json.loads(f.read_text()); ms = [(i["id"], m["in_s"], m["out_s"], m["score"]) for i in r["items"] for m in i["moments"]]
    ms.sort(key=lambda m: -m[3]); sc = np.array([m[3] for m in ms]); found = []; err = []
    for n, a, b, _ in own:
        best = None
        for k, (i, s, e, q) in enumerate(ms):
            if i != n: continue
            ov = 1 if a is None else (min(b, e) - max(a, s)) / max(.1, min(b - a, e - s))
            if ov >= .5 and best is None: best = k; err += [] if a is None else [abs(s - a)]
        found.append(best)
    runs[r["run"]] = {(i, round(s)): q for i, s, e, q in ms}; half = len(ms) / 2
    secs = lambda k: sum(max(0, m[2] - m[1]) for m in ms[:k])
    print(f"\nrun {r['run']} {r['model']} {r.get('prompt','v1')}{' +taste' if r.get('taste') else ''} batch {r['batch']}: {len(ms)} moments, scores {sc.min()}-{sc.max()} median {np.median(sc):.0f}, Rs {r['inr']}, invalid {r['invalid']}/{r['calls']}, {r['seconds']}s")
    print("  found:", sum(f is not None for f in found), " top half:", sum(f is not None and f < half for f in found), " top 25:", sum(f is not None and f < 25 for f in found), f" top-half footage {secs(int(half)):.0f}s")
    print("  start error: median %.1fs, within 1s %.0f%%, within 2s %.0f%%" % (np.median(err), 100 * np.mean(np.array(err) <= 1), 100 * np.mean(np.array(err) <= 2)) if err else "")
    print("  ranks:", [(n[-9:], None if f is None else f + 1) for (n, *_), f in zip(own, found)])
