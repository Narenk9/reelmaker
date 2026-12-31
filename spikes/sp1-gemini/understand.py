"""SP1 step 2: one full pass of media understanding. usage: understand.py RUN BATCH_SIZE [MODEL]"""
import base64, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, "/work/spikes/sp1-gemini")
from gem import ask, spent
run, size = sys.argv[1], int(sys.argv[2]); model = sys.argv[3] if len(sys.argv) > 3 else "gemini-3.5-flash-lite"
S, N, I = {"type": "string"}, {"type": "number"}, {"type": "integer"}
E = lambda *v: {"type": "string", "enum": list(v)}
MOMENT = {"type": "object", "properties": {
    "in_s": N, "out_s": N, "peak_s": N, "what": {**S, "description": "one short sentence"}, "why": {**S, "description": "the evidence for the score"},
    "shot": E("selfie", "group", "person", "scenery", "action", "detail", "crowd"), "emotion": E("joy", "excitement", "calm", "awe", "tenderness", "funny", "neutral"),
    "score": {**I, "description": "0-100: how much this belongs in a 60 second highlight reel of the whole trip"}},
    "required": ["in_s", "out_s", "peak_s", "what", "why", "shot", "emotion", "score"]}
SCHEMA = {"type": "object", "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {
    "id": S, "summary": S, "problems": {"type": "array", "items": E("blurry", "shaky", "dark", "overexposed", "dull", "duplicate", "blocked")},
    "moments": {"type": "array", "items": MOMENT}}, "required": ["id", "summary", "problems", "moments"]}}}, "required": ["items"]}
PROMPT = """You choose footage for a 60 second vertical highlight reel of one person's trip with friends.
Each item below is a clip or a photo, introduced by its id. Return every id exactly once, in order.
For a clip, list the 1 to 4 moments worth keeping, or none if nothing is. Each moment is one continuous stretch of 2 to 12 seconds.
Times are seconds from the start of that clip, with one decimal, and must lie inside the clip.
For a photo, return one moment with in_s, out_s and peak_s all 0.
Score hard and use the whole range: 90+ only for a shot that could open or close the reel, 50 for usable filler, below 30 for skip.
Reward wide scenery with a person in it, smooth camera motion, real emotion, friends together and one-off events. Punish blur, dull stretches and near-duplicates.
Describe people only by what they do and wear. Never guess who they are."""
V2 = """
Look through the whole clip, to its last second. Work out where the action, the place, the framing or the camera move changes, and return a separate moment for each good stretch.
Return about one moment for every 8 seconds of clip, at most 6, and never merge different scenes. Score each moment on its own merit."""
TASTE = """
What this person likes: """ + (sys.argv[5] if len(sys.argv) > 5 else "")
ver = sys.argv[4] if len(sys.argv) > 4 else "v1"
if ver != "v1": PROMPT = PROMPT.replace("list the 1 to 4 moments worth keeping, or none if nothing is.", "list its moments.") + V2
if len(sys.argv) > 5: PROMPT += TASTE
media = sorted(Path("/out/sp1/media").glob("*.*"), key=lambda p: p.name); media = [p for p in media if ".part" not in p.name]
batches = [media[i::-(-len(media) // size)] for i in range(-(-len(media) // size))]   # spread clips and photos evenly

SHORT = {p.stem: f"item-{i}" for i, p in enumerate(media, 1)}; LONG = {v: k for k, v in SHORT.items()}   # plain ids: the model mangled names with brackets

def one(k):
    parts = [{"type": "text", "text": PROMPT}]
    for p in batches[k]:
        vid = p.suffix == ".mp4"
        parts += [{"type": "text", "text": f"id: {SHORT[p.stem]}"}, {"type": "video" if vid else "image", "mime_type": "video/mp4" if vid else "image/jpeg", "data": base64.b64encode(p.read_bytes()).decode()}]
    schema = json.loads(json.dumps(SCHEMA)); schema["properties"]["items"]["items"]["properties"]["id"] = E(*[SHORT[p.stem] for p in batches[k]])   # only these ids are possible
    t = time.time(); text, u, inr = ask(model, parts, schema, f"R1-{run}-{k}")
    ids = [p.stem for p in batches[k]]
    try: items = json.loads(text)["items"]; err = None; [i.update(id=LONG.get(i["id"], i["id"])) for i in items]
    except Exception as e: return k, [], f"bad JSON: {e}", inr, u
    if [i["id"] for i in items] != ids: err = f"ids differ: missing {set(ids) - {i['id'] for i in items}}"
    print(f"batch {k}: {len(ids)} items, {u.get('total_input_tokens')} in, {u.get('total_output_tokens')} out + {u.get('total_thought_tokens')} thought, Rs {inr:.2f}, {time.time() - t:.0f}s", err or "", flush=True)
    return k, items, err, inr, u
t = time.time()
with ThreadPoolExecutor(3) as ex: res = list(ex.map(one, range(len(batches))))
out = {"run": run, "model": model, "prompt": ver, "taste": len(sys.argv) > 5, "batch": size, "calls": len(res), "invalid": sum(bool(r[2]) for r in res), "inr": round(sum(r[3] for r in res), 2), "seconds": round(time.time() - t), "usage": [r[4] for r in res], "items": [i for r in res for i in r[1]]}
Path(f"/out/sp1/run-{run}.json").write_text(json.dumps(out, indent=1)); print({k: v for k, v in out.items() if k not in ("items", "usage")}, "total so far Rs", round(spent(), 2))
