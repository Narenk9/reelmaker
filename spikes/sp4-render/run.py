"""SP4 step 2: face-following crop paths, then the same 60s edit at 480p and 1080p, from proxies and originals.

usage: run.py ORIGINALS FACTS PROXIES SONG OUT
"""
import json, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, "/work/spikes/common")
import cv2, numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter
from faces import Faces

src, facts, prox, song, out = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3]), sys.argv[4], Path(sys.argv[5])
(out / "seg").mkdir(parents=True, exist_ok=True)
FPS, SHOT, N = 30, 3.0, 20
TONEMAP = "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,"
clips = [r for r in facts if r.get("dur", 0) >= 5 and (prox / (Path(r["file"]).stem + ".mp4")).exists()]
wide = [r for r in clips if r["w"] > r["h"]]
tall = [r for r in clips if r["w"] <= r["h"]]
picked = (wide + tall)[:N]
picked.sort(key=lambda r: r["file"])
F = Faces(.75); cv2.setNumThreads(4)


def crop_path(clip, start):
    """x centre (0..1) per output frame, plus how well the subject stays inside."""
    cap = cv2.VideoCapture(str(clip)); cap.set(cv2.CAP_PROP_POS_MSEC, start * 1000)
    W, H = cap.get(3), cap.get(4); half = (H * 9 / 16) / W / 2
    n = int(SHOT * FPS); step = 6; obs = []; last = None
    for i in range(n):
        ok, im = cap.read()
        if not ok: break
        if i % step: continue
        best = None
        for f in F.detect(im, 960):
            cx = (f[0] + f[2] / 2) / W; score = f[2] * f[3] / (W * H)
            if last is not None: score *= np.exp(-abs(cx - last) * 6)   # stay with the same person
            if best is None or score > best[0]: best = (score, cx, f[2] / W)
        if best: last = best[1]
        obs.append((i, best[1] if best else np.nan, best[2] if best else 0))
    if not obs or np.isnan([o[1] for o in obs]).all():
        return np.full(n, .5), None
    t, x, w = map(np.array, zip(*obs)); good = ~np.isnan(x)
    raw = np.interp(np.arange(n), t[good], median_filter(x[good], 3, mode="nearest"))
    held = raw.copy(); cur = raw[0]; band = half * .30                  # deadband: ignore small moves
    for i, v in enumerate(raw):
        if abs(v - cur) > band: cur = v - np.sign(v - cur) * band
        held[i] = cur
    p = np.clip(gaussian_filter1d(held, FPS * .35, mode="nearest"), half, 1 - half)
    inside = [abs(x[k] - p[t[k]]) + w[k] / 2 <= half for k in np.where(good)[0]]
    v = np.diff(p) * 1080 / (2 * half)                                    # output px per frame
    return p, {"seen": round(float(good.mean()), 2), "inside": round(float(np.mean(inside)), 3), "samples": len(inside),
               "hits": int(np.sum(inside)), "max_px_per_frame": round(float(abs(v).max()), 1),
               "reversals": int((np.diff(np.sign(v[abs(v) > .5])) != 0).sum())}


t0 = time.time(); plan = []
for r in picked:
    start = round(max(0, (min(20, r["dur"]) - SHOT) * .4), 2); p = prox / (Path(r["file"]).stem + ".mp4")
    path, q = crop_path(p, start) if r["w"] > r["h"] else (None, None)
    plan.append((r, p, start, path, q))
path_s = time.time() - t0
qs = [(r["file"], q) for r, _, _, path, q in plan if path is not None]
for f, q in qs: print(f, q)


def segment(job):
    i, (r, p, start, path, _), kind, h = job
    w = {854: 480, 1920: 1080}[h]; orig = kind == "orig"; dst = out / "seg" / f"{kind}-{h}-{i:02}.mp4"
    vf = f"fps={FPS}," + (TONEMAP if orig and r["hdr"] else "")
    if path is None:
        vf += f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h}"
    else:
        sw = round(h * r["w"] / r["h"] / 2) * 2; cmd = out / "seg" / f"{kind}-{h}-{i:02}.cmd"
        xs = np.clip(path * sw - w / 2, 0, sw - w)
        cmd.write_text("\n".join(f"{k / FPS:.4f} crop x {x:.0f};" for k, x in enumerate(xs)))
        vf += f"scale={sw}:{h}:flags=lanczos,sendcmd=f={cmd},crop={w}:{h}:{xs[0]:.0f}:0"
    enc = ["-preset", "ultrafast", "-crf", "24"] if h == 854 else ["-preset", "veryfast", "-crf", "16"]
    if FAST: vf = vf.replace("lanczos", "bilinear")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(start), "-i", str(src / r["file"] if orig else p), "-t", str(SHOT), "-an",
                    "-vf", vf + ",format=yuv420p,setsar=1", "-c:v", "libx264", *enc, "-threads", "2", str(dst)], check=True)
    return dst


def render(kind, h):
    t = time.time()
    with ThreadPoolExecutor(3) as ex:
        segs = list(ex.map(segment, [(i, s, kind, h) for i, s in enumerate(plan)]))
    a = time.time() - t; lst = out / "seg" / "list.txt"; lst.write_text("".join(f"file '{s}'\n" for s in segs))
    enc = ["-preset", "ultrafast", "-crf", "26"] if h == 854 else ["-preset", "veryfast", "-b:v", "14M", "-maxrate", "16M", "-bufsize", "28M"]
    if FAST: enc = None
    # Re-encoded on purpose: titles and transitions will need this pass in the product.
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", song, "-map", "0:v", "-map", "1:a",
                    "-t", str(SHOT * len(segs)), "-af", "loudnorm=I=-14:TP=-1.5", "-c:v", *(["libx264", *enc] if enc else ["copy"]), "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
                    "-movflags", "+faststart", str(out / f"reel-{"fast" if FAST else kind}-{h}.mp4")], check=True)
    row = {"kind": kind, "height": h, "segments_s": round(a, 1), "assemble_s": round(time.time() - t - a, 1), "total_s": round(time.time() - t, 1)}
    print(json.dumps(row), flush=True); return row


FAST = len(sys.argv) > 6  # join segments without a second encode, cheaper scaler
if FAST:
    print(json.dumps({"fast": [render("proxy", 854), render("proxy", 1920)]})); sys.exit()
rows = [render("proxy", 854), render("proxy", 1920), render("orig", 1920)]
hits = sum(q["hits"] for _, q in qs if q); tot = sum(q["samples"] for _, q in qs if q)
print(json.dumps({"crop_path_s": round(path_s, 1), "wide_shots": len(qs), "with_faces": sum(q is not None for _, q in qs), "subject_inside": round(hits / max(tot, 1), 3), "samples": tot}))
(out / "summary.json").write_text(json.dumps({"render": rows, "paths": qs}, indent=1))
