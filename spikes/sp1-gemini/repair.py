"""Runs 5-7: the small model garbled ids like "m04" into "m0400:00" but kept the order, so map by position."""
import json
from pathlib import Path
media = [p.stem for p in sorted(Path("/out/sp1/media").glob("*.*"), key=lambda p: p.name)]
for f in sorted(Path("/out/sp1").glob("run-[567]-*.json")):
    r = json.loads(f.read_text()); n = -(-len(media) // r["batch"]); order = [x for i in range(n) for x in media[i::n]]
    assert len(order) == len(r["items"]); known = [(i["id"], o) for i, o in zip(r["items"], order) if i["id"] in media]
    assert all(a == b for a, b in known), "order changed"
    for i, o in zip(r["items"], order): i["id"] = o
    f.write_text(json.dumps(r, indent=1)); print(f.name, len(known), "ids confirmed the order")
