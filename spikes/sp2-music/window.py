"""SP2 extra: pick the best 60s of a song automatically, and export it plus the plain first 60s to compare."""
import json, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from beat_this.inference import Audio2Beats
SR, WIN = 22050, 60.0
src, sp2, out = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
model = Audio2Beats(checkpoint_path="final0", device="cpu", dbn=False)
m = lambda s: f"{int(s // 60)}:{s % 60:04.1f}"
sec = lambda t: int(t.split(":")[0]) * 60 + float(t.split(":")[1])
for row in sp2:
    f = src / (row["song"] + ".mp3"); raw = out / "tmp.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(SR), str(raw)], check=True)
    y, _ = sf.read(raw, dtype="float32"); raw.unlink(); _, d = model(y, SR); d = np.asarray(d)
    hop = SR // 2; e = np.array([np.sqrt((y[i:i + hop] ** 2).mean()) for i in range(0, len(y) - hop, hop)]); e = 20 * np.log10(e + 1e-6)
    loud = np.percentile(e, 80); k = np.convolve(e, np.ones(8) / 8, "same"); up = np.where(k > loud - 6)[0]
    marks = [sec(s) for s in row["sections"]]; best = []
    for s in d[d <= len(y) / SR - WIN]:
        w = e[int(s * 2):int((s + WIN) * 2)]
        near = min([abs(s - x) for x in marks] or [9])
        end = min([abs(s + WIN - x) for x in marks + [len(y) / SR]])
        score = np.clip(w - loud, -20, 0).mean() + 2 * (near < .3) + 1 * (end < 2.5) - .5 * max(0, loud - 6 - e[int(s * 2):int(s * 2) + 8].mean())
        best.append((float(score), float(s)))
    picks = []
    for sc, s in sorted(best, reverse=True):
        if all(abs(s - p) > 12 for _, p in picks): picks.append((sc, s))
        if len(picks) == 3: break
    print(json.dumps({"song": row["song"][:26], "length": m(len(y) / SR), "music_gets_going_at": m(up[0] / 2), "loudness_first_10s_vs_peak_db": round(float(e[:20].mean() - loud), 1), "picks": [f"{m(s)}-{m(s + WIN)} ({sc:.1f})" for sc, s in picks]}))
    for name, s in [("A automatic pick", picks[0][1]), ("B plain start", 0)]:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(s), "-t", "60", "-i", str(f), "-af", "afade=t=in:d=0.05,afade=t=out:st=58.5:d=1.5", "-b:a", "192k", str(out / f"{row['song'][:26].strip()} - {name}.mp3")], check=True)
