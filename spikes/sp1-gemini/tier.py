"""Text only: is this key on the paid tier? Free keys can't use context caching or Search with Flash-Lite."""
import json, sys
sys.path.insert(0, "/work/spikes/sp1-gemini")
from gem import post, KEY
from pathlib import Path
Path("/out/sp1").mkdir(exist_ok=True)
print("key present:", bool(KEY))
M = "gemini-3.5-flash-lite"
c, r = post(f"models/{M}:countTokens", {"contents": [{"parts": [{"text": "hi"}]}]}); print("model reachable:", c, "" if c == 200 else json.dumps(r)[:400])
c, r = post("cachedContents", {"model": f"models/{M}", "ttl": "60s", "contents": [{"role": "user", "parts": [{"text": "The quick brown fox jumps over the lazy dog. " * 900}]}]})
print("context caching:", c, json.dumps(r.get("usageMetadata") or r)[:700])
c, r = post("interactions", {"model": M, "store": False, "input": "Reply with the word ok."})
print("plain call:", c, json.dumps(r)[:900])
