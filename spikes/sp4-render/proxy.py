"""SP4 step 1: make the 1080p, constant-fps, SDR H.264 proxies and time them."""
import json, subprocess, sys, time
from pathlib import Path

src, facts, out = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
TONEMAP = ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
           "zscale=t=bt709:m=bt709:r=tv,")
shard, of = (int(x) for x in (sys.argv[4] if len(sys.argv) > 4 else "0/1").split("/"))
only = sys.argv[5].split(",") if len(sys.argv) > 5 else None
rows = []
for n, r in enumerate(facts):
    if n % of != shard or (only and r["file"] not in only):
        continue
    if not r.get("dur") or r["file"].lower().endswith((".heic", ".jpg")):
        continue
    dst = out / (Path(r["file"]).stem + ".mp4")
    if dst.exists():
        continue
    scale = "scale=-2:'min(1080,ih)'" if r["w"] >= r["h"] else "scale='min(1080,iw)':-2"
    vf = scale + "," + (TONEMAP if r["hdr"] else "") + "format=yuv420p,fps=30"
    t = time.time()
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src / r["file"]), "-t", "20", "-map", "0:v:0", "-map", "0:a:0?",
                        "-map_metadata", "-1", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                        "-g", "30", "-c:a", "aac", "-threads", "4", str(dst)], capture_output=True, text=True)
    s = time.time() - t
    rows.append({"file": r["file"], "clip_s": min(20, r["dur"]), "cpu_s": round(s, 1), "x_realtime": round(min(20, r["dur"]) / s, 2),
                 "ok": p.returncode == 0, "err": p.stderr[-200:]})
    print(json.dumps(rows[-1]), flush=True)
(out / f"proxy-times-{"solo" if only else shard}.json").write_text(json.dumps(rows, indent=1))
