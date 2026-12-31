"""List the technical facts of every clip and photo. Prints no location data."""
import json, subprocess, sys
from pathlib import Path

rows = []
for p in sorted(Path(sys.argv[1]).iterdir()):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(p)],
                         capture_output=True, text=True)
    info = json.loads(out.stdout or "{}")
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    if not v:
        rows.append({"file": p.name, "error": out.stderr.strip()[:80]})
        continue
    rot = next((int(d["rotation"]) for d in v.get("side_data_list", []) if "rotation" in d), 0)
    w, h = v["width"], v["height"]
    if rot % 180:
        w, h = h, w
    f = lambda s: round(eval(s), 2) if s and s != "0/0" else 0
    r, a = f(v.get("r_frame_rate")), f(v.get("avg_frame_rate"))
    rows.append({"file": p.name, "w": w, "h": h, "codec": v["codec_name"], "fps": a, "vfr": abs(r - a) > 0.05,
                 "hdr": v.get("color_transfer") in ("smpte2084", "arib-std-b67"), "rot": rot,
                 "dur": round(float(info["format"].get("duration", 0)), 1), "mb": round(p.stat().st_size / 1e6)})
Path(sys.argv[2]).write_text(json.dumps(rows, indent=1))
for r in rows:
    print(*r.values(), sep="\t")
