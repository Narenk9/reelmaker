"""The same work on every host: a 3-shot 480p preview, a 60s 1080p export, and one 4K HDR clip ingest. Generated clips only."""
import json, os, subprocess, tempfile, time, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
BOOT, WHO, used = time.time(), uuid.uuid4().hex[:8], 0
C = Path(os.environ.get("CLIPS", "/clips"))
TM = "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,"
ff = lambda *a: subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, a)], check=True)

def reel(shots, h, d):
    w, sw = (480, 1518) if h == 854 else (1080, 3414); enc = ("ultrafast", 24) if h == 854 else ("veryfast", 16)
    def one(i):
        o = d / f"{i:02}.mp4"
        ff("-ss", i % 3, "-i", C / f"clip{i % 4}.mp4", "-t", 3, "-an", "-vf", f"scale={sw}:{h}:flags=bilinear,crop={w}:{h}:x='(iw-ow)*(0.4+0.05*t)':y=0,format=yuv420p,setsar=1", "-c:v", "libx264", "-preset", enc[0], "-crf", enc[1], "-threads", 2, o); return o
    with ThreadPoolExecutor(3) as ex: segs = list(ex.map(one, range(shots)))
    (d / "l.txt").write_text("".join(f"file '{s}'\n" for s in segs)); out = d / "out.mp4"
    ff("-f", "concat", "-safe", 0, "-i", d / "l.txt", "-i", C / "song.m4a", "-map", "0:v", "-map", "1:a", "-t", shots * 3, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5", "-c:a", "aac", "-ar", 48000, "-movflags", "+faststart", out)
    return out

def run(kind):
    global used
    t, cold = time.time(), used == 0; used += 1
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        if kind == "preview": out = reel(3, 854, d)
        elif kind == "export": out = reel(20, 1920, d)
        elif kind == "ingest": out = d / "o.mp4"; ff("-i", C / "hdr4k.mp4", "-vf", f"scale=1920:1080,{TM}format=yuv420p,fps=30", "-c:v", "libx264", "-preset", "veryfast", "-crf", 18, out)
        else: raise ValueError(kind)
        mb = out.stat().st_size / 1e6
    return {"kind": kind, "work_s": round(time.time() - t, 2), "cold": cold, "who": WHO, "mb": round(mb, 1), "cpus": len(os.sched_getaffinity(0))}
