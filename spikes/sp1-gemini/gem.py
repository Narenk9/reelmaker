"""Tiny Gemini client for SP1: stateless calls, a cost ledger and a hard stop. Never prints the key."""
import csv, datetime, fcntl, json, os, time, urllib.error, urllib.request
from pathlib import Path
BASE = "https://generativelanguage.googleapis.com/v1beta"
KEY = os.environ.get("GEMINI_API_KEY", "").strip()
USD = {"gemini-3.5-flash-lite": (.30, 2.50), "gemini-3.8-flash": (.75, 3.75)}   # official, until 2026-12-31
INR, STOP = 95.0, 150.0   # deliberately high exchange rate, so the stop comes early
LEDGER = Path("/out/sp1/spend.csv")

def spent(): return sum(float(r["inr"]) for r in csv.DictReader(LEDGER.open())) if LEDGER.exists() else 0.0

def post(path, body, timeout=300):
    if not KEY: raise SystemExit("GEMINI_API_KEY is missing or empty in .env.local")
    req = urllib.request.Request(f"{BASE}/{path}", json.dumps(body).encode(), {"x-goog-api-key": KEY, "Content-Type": "application/json", "Api-Revision": "2026-05-20"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}")

def ask(model, parts, schema, label, **cfg):
    if spent() >= STOP: raise SystemExit(f"Stopped: spend reached Rs {STOP}")
    body = {"model": model, "input": parts, "store": False, "response_format": {"type": "text", "mime_type": "application/json", "schema": schema}, **cfg}
    for wait in (5, 20, 45, 0):
        t = time.time(); code, r = post("interactions", body)
        if code in (429, 500, 503) and wait: print(label, code, "retry in", wait, flush=True); time.sleep(wait); continue
        break
    if code != 200: raise RuntimeError(f"{label}: HTTP {code} {json.dumps(r)[:600]}")
    u = r.get("usage", {}); i, o = u.get("total_input_tokens", 0), u.get("total_output_tokens", 0) + u.get("total_thought_tokens", 0)
    inr = (i * USD[model][0] + o * USD[model][1]) / 1e6 * INR
    with LEDGER.open("a", newline="") as f:
        fcntl.flock(f, fcntl.LOCK_EX); new = f.tell() == 0 and LEDGER.stat().st_size == 0; w = csv.writer(f)
        if new: w.writerow(["date", "label", "model", "in", "out", "inr", "seconds"])
        w.writerow([datetime.date.today(), label, model, i, o, f"{inr:.3f}", round(time.time() - t, 1)])
    text = r.get("output_text") or "".join(c.get("text", "") for s in r.get("steps", r.get("outputs", [])) if s.get("type") in ("model_output", "text", None) for c in s.get("content", [s] if s.get("text") else []))
    return text, u, inr
