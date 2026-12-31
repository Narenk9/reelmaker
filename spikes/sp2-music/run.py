"""SP2: beats and downbeats (Beat This!), plus a simple energy/timbre section finder.

Writes, per song, a click track to judge by ear and a JSON of the numbers.
"""
import json, resource, subprocess, sys, time
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from beat_this.inference import Audio2Beats

torch.set_num_threads(4)
SR = 22050
src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)


def tone(freq, dur, amp):
    t = np.arange(int(SR * dur)) / SR
    return amp * np.sin(2 * np.pi * freq * t) * np.exp(-t * 40)


def sections(y, downbeats, k=4, min_bars=4):
    """Foote novelty over per-bar timbre and loudness, so boundaries land on downbeats."""
    feats = []
    for a, b in zip(downbeats[:-1], downbeats[1:]):
        x = y[int(a * SR):int(b * SR)]
        spec = np.abs(np.fft.rfft(x, 16384)) ** 2
        edges = np.geomspace(40, 10000, 25) * 16384 / SR
        bands = [spec[int(l):max(int(h), int(l) + 1)].mean() for l, h in zip(edges[:-1], edges[1:])]
        feats.append(np.log(np.array(bands) + 1e-9))
    f = np.array(feats)
    f = (f - f.mean(0)) / (f.std(0) + 1e-9)
    sim = -((f[:, None] - f[None]) ** 2).mean(-1)
    n = len(f)
    nov = np.zeros(n)
    for i in range(1, n):
        m = min(k, i, n - i)
        if m < 2:
            continue
        nov[i] = sim[i-m:i, i-m:i].mean() + sim[i:i+m, i:i+m].mean() - 2 * sim[i-m:i, i:i+m].mean()
    picks = []
    for i in np.argsort(-nov):
        if nov[i] < nov.mean() + 0.75 * nov.std():
            break
        if all(abs(i - j) >= min_bars for j in picks):
            picks.append(int(i))
    return sorted(float(downbeats[i]) for i in picks)


summary = []
for song in sorted(src.glob("*.mp3")):
    wav = out / (song.stem + ".wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(song), "-ac", "1", "-ar", str(SR), str(wav)], check=True)
    y, _ = sf.read(wav, dtype="float32")
    row = {"song": song.stem, "seconds": round(len(y) / SR, 1)}
    beats = {}
    for name in ("final0", "small0"):
        model = Audio2Beats(checkpoint_path=name, device="cpu", dbn=False)
        t = time.time()
        b, d = model(y, SR)
        beats[name] = (np.asarray(b), np.asarray(d))
        row[name + "_cpu_s"] = round(time.time() - t, 1)
    b, d = beats["final0"]
    ibi = np.diff(b)
    row |= {"bpm": round(60 / np.median(ibi), 1), "beats": len(b), "downbeats": len(d),
            "beat_jitter_ms": round(float(np.std(ibi[np.abs(ibi - np.median(ibi)) < .1]) * 1000), 1),
            "odd_gaps": int((np.abs(ibi / np.median(ibi) - 1) > .2).sum()),
            "beats_per_bar": {int(k): int(v) for k, v in zip(*np.unique([((b >= x - .01) & (b < z - .01)).sum() for x, z in zip(d[:-1], d[1:])], return_counts=True))}}
    s = beats["small0"][0]
    row["small_agrees"] = round(float(np.mean([np.min(np.abs(s - x)) < .07 for x in b])), 3)
    t = time.time()
    sec = sections(y, d)
    row["sections_s"] = round(time.time() - t, 2)
    row["sections"] = [f"{int(x // 60)}:{x % 60:04.1f}" for x in sec]
    mix = y * 0.55
    def put(at, snd):
        i = int(at * SR); e = min(len(mix), i + len(snd)); mix[i:e] += snd[:e - i]
    for x in b: put(x, tone(1000, .05, .35))
    for x in d: put(x, tone(1800, .07, .5))
    for x in sec: put(x, tone(500, .6, .0) + .5 * np.sin(2 * np.pi * 500 * np.arange(int(SR * .6)) / SR))
    sf.write(wav, np.clip(mix, -1, 1), SR)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-b:a", "192k", str(out / (song.stem + " - clicks.mp3"))], check=True)
    wav.unlink()
    summary.append(row)
    print(json.dumps(row), flush=True)
print("peak_mb", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
(out / "summary.json").write_text(json.dumps(summary, indent=1))
