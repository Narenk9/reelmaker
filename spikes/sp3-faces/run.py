"""SP3: detect and group faces, sweep the cosine threshold. Nothing leaves this machine."""
import base64, json, pickle, sys, time
from pathlib import Path
sys.path.insert(0, "/work/spikes/common")
import cv2, numpy as np
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import squareform
from faces import Faces
register_heif_opener()
src, prox, out = map(Path, sys.argv[1:4]); out.mkdir(parents=True, exist_ok=True)
F = Faces(); cv2.setNumThreads(4)
rec = []; t0 = time.time(); frames = 0

def take(img, item, t):
    global frames; frames += 1
    fs = F.detect(img)
    for i, f in enumerate(fs):
        x, y, w, h = f[:4]
        if min(w, h) < 40: continue
        m = int(.25 * max(w, h)); a = img[max(0, int(y) - m):int(y + h) + m, max(0, int(x) - m):int(x + w) + m]
        ok, j = cv2.imencode(".jpg", cv2.resize(a, (112, 112)), [1, 80])
        rec.append({"item": item, "t": t, "size": float(min(w, h)), "sharp": float(cv2.Laplacian(cv2.cvtColor(a, 6), cv2.CV_64F).var()),
                    "v": F.embed(img, f), "jpg": base64.b64encode(j).decode()})

cache = out / "faces.pkl"
if cache.exists():
    rec, frames, t0 = pickle.loads(cache.read_bytes()); t0 = time.time() - t0
for p in [] if cache.exists() else sorted(src.iterdir()):
    if p.suffix.lower() in (".jpg", ".heic"):
        im = ImageOps.exif_transpose(Image.open(p)).convert("RGB"); im.thumbnail((2048, 2048))
        take(np.array(im)[:, :, ::-1].copy(), p.name, 0)
for p in [] if cache.exists() else sorted(prox.glob("*.mp4")):
    cap = cv2.VideoCapture(str(p)); fps = cap.get(5) or 30; n = int(cap.get(7)); step = max(int(fps * 2), n // 12, 1); i = 0
    while cap.grab():
        if i % step == 0:
            ok, im = cap.retrieve()
            if ok: take(im, p.stem, round(i / fps, 1))
        i += 1
V = np.array([r["v"] for r in rec]); N = len(rec)
secs = time.time() - t0
if not cache.exists(): cache.write_bytes(pickle.dumps((rec, frames, secs)))
sim = V @ V.T
# Faces in the same frame are certainly different people: a free ground truth for wrong merges.
same_frame = np.array([[a["item"] == b["item"] and a["t"] == b["t"] and i != j for j, b in enumerate(rec)] for i, a in enumerate(rec)])
D = np.clip(1 - sim, 0, 2); np.fill_diagonal(D, 0); Z = linkage(squareform(D, checks=False), "average")
rows = []
for th in np.arange(.20, .601, .05):
    c = fcluster(Z, 1 - th, "distance"); size = np.bincount(c)[1:]
    pairs = np.triu(same_frame, 1); bad = (pairs & (c[:, None] == c[None])).sum()
    rows.append({"threshold": round(float(th), 2), "groups": int(len(size)), "groups_ge5": int((size >= 5).sum()),
                 "faces_in_ge5": round(float(size[size >= 5].sum() / N), 2), "wrong_merges": int(bad), "same_frame_pairs": int(pairs.sum())})
    print(json.dumps(rows[-1]))
print(json.dumps({"faces": N, "frames": frames, "seconds": round(secs, 1), "ms_per_frame": round(secs * 1000 / max(frames, 1))}))
if same_frame.any(): print("same-frame similarity p50/p95/max", np.round(np.percentile(sim[same_frame], [50, 95, 100]), 2))
pick = [float(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else [.30, .40]
h = ["<meta charset=utf-8><title>SP3 face groups</title><style>body{font:14px sans-serif;margin:20px}img{width:72px;margin:2px;border-radius:6px}h3{margin:14px 0 4px}</style><p>Private: stays on this computer. For each threshold, look for a row that mixes two people, and for one person split over several rows."]
for th in pick:
    c = fcluster(Z, 1 - th, "distance"); h.append(f"<h1>Threshold {th}</h1>")
    order = sorted(set(c), key=lambda k: -(c == k).sum())
    for n, k in enumerate(order):
        ids = np.where(c == k)[0]
        if len(ids) < 3: continue
        show = ids[np.linspace(0, len(ids) - 1, min(24, len(ids))).astype(int)]
        h.append(f"<h3>Group {n + 1} ({len(ids)} faces)</h3>" + "".join(f"<img title='{rec[i]['item']}' src='data:image/jpeg;base64,{rec[i]['jpg']}'>" for i in show))
(out / "face-groups.html").write_text("\n".join(h))
(out / "summary.json").write_text(json.dumps(rows, indent=1))
th = pick[-1]; c = fcluster(Z, 1 - th, "distance"); strips = []
for k in sorted(set(c), key=lambda k: -(c == k).sum())[:14]:
    ids = np.where(c == k)[0]; show = ids[np.linspace(0, len(ids) - 1, min(12, len(ids))).astype(int)]
    row = np.full((112, 112 * 12 + 60, 3), 255, np.uint8); cv2.putText(row, str(len(ids)), (4, 64), 0, .8, (0, 0, 0), 2)
    for n, i in enumerate(show): row[:, 60 + n * 112:172 + n * 112] = cv2.imdecode(np.frombuffer(base64.b64decode(rec[i]["jpg"]), np.uint8), 1)
    strips.append(row)
cv2.imwrite(str(out / "groups.jpg"), np.vstack(strips), [1, 85])
