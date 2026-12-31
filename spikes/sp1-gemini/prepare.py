"""SP1 step 1: small, metadata-free copies for the AI. Clips: 480p short side, first 3 min. Photos: 1024 px JPEG."""
import json, subprocess, sys, time
from pathlib import Path
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener
register_heif_opener()
src, out = Path(sys.argv[1]), Path(sys.argv[2]); shard, of = map(int, sys.argv[3].split("/")); out.mkdir(parents=True, exist_ok=True)
TM = "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,"
for n, p in enumerate(sorted(src.iterdir())):
    if n % of != shard: continue
    if p.suffix.lower() in (".jpg", ".jpeg", ".heic", ".png"):
        im = ImageOps.exif_transpose(Image.open(p)).convert("RGB"); im.thumbnail((1024, 1024))
        clean = Image.new("RGB", im.size); clean.paste(im); clean.save(out / (p.stem + ".jpg"), quality=85); continue
    dst = out / (p.stem + ".mp4")
    if dst.exists(): continue
    v = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", str(p)], capture_output=True, text=True).stdout)["streams"][0]
    hdr = v.get("color_transfer") in ("smpte2084", "arib-std-b67"); t = time.time()
    vf = "fps=10,scale='if(gt(iw,ih),-2,480)':'if(gt(iw,ih),480,-2)':flags=fast_bilinear," + (TM if hdr else "") + "format=yuv420p"
    tmp = out / (p.stem + ".part.mp4")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(p), "-t", "180", "-map", "0:v:0", "-map", "0:a:0?", "-map_metadata", "-1", "-map_chapters", "-1",
                    "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-c:a", "aac", "-ac", "1", "-b:a", "48k", str(tmp)], capture_output=True, text=True)
    if r.returncode: print("FAILED", p.name, r.stderr[-200:], flush=True); continue
    tmp.rename(dst); print(p.name, round(time.time() - t, 1), "s", dst.stat().st_size // 1000, "KB", flush=True)
