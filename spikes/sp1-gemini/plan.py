"""SP1 step 4: the director. It sees every moment (text plus one small frame) and plans the reel. usage: plan.py RUN LABEL "TASTE" """
import base64, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, "/work/spikes/sp1-gemini")
from gem import ask, spent
run, label, taste = sys.argv[1:4]
S = {"type": "string"}
SCHEMA = {"type": "object", "properties": {"story": S, "opener": S, "closer": S, "acts": {"type": "array", "items": {"type": "object", "properties": {
    "name": S, "share_percent": {"type": "integer"}, "why": S, "moment_ids": {"type": "array", "items": S}}, "required": ["name", "share_percent", "why", "moment_ids"]}},
    "left_out_but_close": {"type": "array", "items": S}}, "required": ["story", "opener", "closer", "acts", "left_out_but_close"]}
items = json.loads(Path(f"/out/sp1/run-{run}.json").read_text())["items"]
ms = [(i["id"], m) for i in sorted(items, key=lambda i: i["id"]) for m in i["moments"]]
def frame(a):
    n, m = a; v = Path(f"/out/sp1/media/{n}.mp4"); src = v if v.exists() else v.with_suffix(".jpg")
    seek = ["-ss", str(max(0, min(m["peak_s"], m["out_s"] - .2)))] if v.exists() else []
    return subprocess.run(["ffmpeg", "-v", "error", *seek, "-i", str(src), "-frames:v", "1", "-vf", "scale=256:256:force_original_aspect_ratio=decrease", "-f", "mjpeg", "-"], capture_output=True).stdout
with ThreadPoolExecutor(4) as ex: fr = list(ex.map(frame, ms))
P = f"""You direct a 60 second vertical highlight reel of one trip, cut to one energetic song.
Below are all candidate moments: id, clip, length, description and one frame. The clip name starts with the date and time when it is known.
Compare them with each other, not just by their first score, and choose 18 to 22 for the reel. Group them into 3 to 5 acts that tell the trip as a story. Shares add up to 100.
Open with the strongest hook and end on a shot that feels like an ending. Mix shot types. Avoid two moments that look alike. Put 5 near misses in left_out_but_close.
Use only the ids given. Don't give timings; code decides those.
What this person likes: {taste}"""
parts = [{"type": "text", "text": P}]
for k, ((n, m), j) in enumerate(zip(ms, fr)):
    parts.append({"type": "text", "text": f"id: k{k:03} | {n} | {m['out_s'] - m['in_s']:.0f}s | {m['shot']} | {m['emotion']} | first score {m['score']} | {m['what']}"})
    if j: parts.append({"type": "image", "mime_type": "image/jpeg", "data": base64.b64encode(j).decode()})
text, u, inr = ask("gemini-3.8-flash", parts, SCHEMA, f"R2-{label}")
p = json.loads(text); used = [x for a in p["acts"] for x in a["moment_ids"]]; ok = {f"k{k:03}" for k in range(len(ms))}
print(f"{label}: {len(ms)} candidates, {len(used)} chosen, {len(set(used) - ok)} unknown ids, {len(used) - len(set(used))} repeats, shares {sum(a['share_percent'] for a in p['acts'])}, {u['total_input_tokens']} in, {u['total_output_tokens']} + {u.get('total_thought_tokens', 0)} out, Rs {inr:.2f}, total Rs {spent():.2f}")
pick = [ms[int(x[1:])] for x in used if x in ok]; near = [ms[int(x[1:])] for x in p["left_out_but_close"] if x in ok]
own = []
for line in Path("/media/best-moments.txt").read_text(encoding="utf-8", errors="replace").splitlines():
    m = re.match(r"\s*(\S+?)\.(?:mp4|mov|jpg|heic)\s*(.*)", line, re.I)
    if m:
        t = re.match(r"(\d+):(\d+)\s*(?:-|to)\s*(\d+):(\d+)", m[2]); own.append((m[1], *((int(t[1]) * 60 + int(t[2]), int(t[3]) * 60 + int(t[4])) if t else (None, None))))
hit = lambda o, L: any(n == o[0] and (o[1] is None or (min(o[2], m["out_s"]) - max(o[1], m["in_s"])) / max(.1, min(o[2] - o[1], m["out_s"] - m["in_s"])) >= .5) for n, m in L)
print("owner moments among candidates:", sum(hit(o, ms) for o in own), " chosen:", sum(hit(o, pick) for o in own), " chosen or near miss:", sum(hit(o, pick + near) for o in own), "of", len(own))
print("opener:", ms[int(p["opener"][1:])][1]["what"] if p["opener"] in ok else p["opener"]); print("closer:", ms[int(p["closer"][1:])][1]["what"] if p["closer"] in ok else p["closer"])
for a in p["acts"]: print(f"- {a['name']} {a['share_percent']}%: {len(a['moment_ids'])} moments")
Path(f"/out/sp1/plan-{label}.json").write_text(json.dumps({"plan": p, "moments": [{"id": f"k{k:03}", "clip": n, **m} for k, (n, m) in enumerate(ms)]}, indent=1))
