"""SP4 step 3: is a 9:16 crop from a 1080p proxy softer than one from a 4K original?

Only one clip is 4K, and it is upright. We cut a 1215x2160 window (exactly what a 9:16 crop of a landscape 4K clip gives)
from the original, and the same window from a half-size proxy, then bring both to 1080x1920 and compare.
"""
import subprocess, sys
from pathlib import Path
import cv2, numpy as np
src, out, start = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
out.mkdir(parents=True, exist_ok=True)
TM = "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
ff = lambda *a: subprocess.run(["ffmpeg", "-y", "-v", "error", *a], check=True)
ff("-ss", start, "-i", src, "-t", "2", "-an", "-vf", f"fps=30,{TM},scale=1080:-2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(out / "proxy.mp4"))
ff("-ss", start, "-i", src, "-t", "2", "-an", "-vf", f"fps=30,{TM},crop=1215:2160,scale=1080:1920:flags=lanczos", "-frames:v", "10", str(out / "orig-%02d.png"))
ff("-i", str(out / "proxy.mp4"), "-vf", "crop=607:1080,scale=1080:1920:flags=lanczos", "-frames:v", "10", str(out / "prox-%02d.png"))
r = []
for i in range(1, 11):
    a, b = (cv2.imread(str(out / f"{k}-{i:02}.png")) for k in ("orig", "prox"))
    r.append([cv2.Laplacian(cv2.cvtColor(x, 6), cv2.CV_64F).var() for x in (a, b)])
r = np.array(r).mean(0)
print(f"detail (Laplacian variance): original {r[0]:.0f}, proxy {r[1]:.0f}, proxy keeps {r[1] / r[0]:.0%}")
c = np.hstack([a[600:1320, 180:900], b[600:1320, 180:900]])
cv2.imwrite(str(out / "side-by-side.jpg"), c, [1, 92])
