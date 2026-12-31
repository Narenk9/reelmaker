"""Prototype: keep or skip the AI's suggested moments, one at a time. Local page, nothing uploaded. usage: review.py RUN COUNT"""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
run, count = sys.argv[1], int(sys.argv[2]); out = Path("/out/sp1/review"); out.mkdir(exist_ok=True)
ms = [{"clip": i["id"], **m} for i in json.loads(Path(f"/out/sp1/run-{run}.json").read_text())["items"] for m in i["moments"]]
ms = sorted(ms, key=lambda m: -m["score"])[:count]
def cut(a):
    k, m = a; v = Path(f"/out/sp1/media/{m['clip']}.mp4")
    if v.exists():
        d = max(1.5, m["out_s"] - m["in_s"]); f = f"{k:02}.mp4"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(m["in_s"]), "-i", str(v), "-t", str(d), "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-threads", "1", "-c:a", "aac", "-movflags", "+faststart", str(out / f)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
    else: f = f"{k:02}.jpg"; (out / f).write_bytes(v.with_suffix(".jpg").read_bytes())
    t = lambda s: f"{int(s // 60)}:{int(s % 60):02}"
    return {"n": k, "src": f, "clip": m["clip"], "time": f"{t(m['in_s'])} to {t(m['out_s'])}" if v.exists() else "photo", "what": m["what"]}
with ThreadPoolExecutor(4) as ex: data = list(ex.map(cut, enumerate(ms, 1)))
html = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Keep or skip</title>
<style>*{box-sizing:border-box}body{margin:0;height:100dvh;display:flex;flex-direction:column;align-items:center;background:#111;color:#eee;font:16px/1.4 system-ui}
#bar{width:100%;height:4px;background:#333}#bar i{display:block;height:100%;background:#7ad19b}#m{flex:1;min-height:0;display:flex;align-items:center;padding:12px}
video,img{max-width:min(94vw,900px);max-height:100%;border-radius:12px}p{margin:4px 16px;text-align:center;max-width:640px}small{color:#aaa}
#b{display:flex;gap:12px;padding:14px}button{font:600 17px system-ui;padding:13px 26px;border:0;border-radius:12px;color:#111;background:#ddd;cursor:pointer}button:focus-visible{outline:3px solid #fff}
#k{background:#7ad19b}#u{background:#333;color:#eee}textarea{width:min(90vw,560px);height:130px;background:#222;color:#eee;border:1px solid #444;border-radius:8px;padding:10px}</style>
<div id=bar><i></i></div><div id=m></div><p id=t></p><p><small id=s></small></p><div id=b><button id=u>Undo (Z)</button><button id=x>Skip (&larr;)</button><button id=k>Keep (&rarr;)</button></div>
<script>const D=__DATA__,$=i=>document.getElementById(i);let c=JSON.parse(localStorage.kr||"[]"),t0=+localStorage.krt||0;
function show(){localStorage.kr=JSON.stringify(c);const i=c.length;document.querySelector("#bar i").style.width=100*i/D.length+"%";
if(i>=D.length)return done();$("b").style.display="flex";const d=D[i],e=document.createElement(d.src.endsWith("mp4")?"video":"img");e.src=d.src;if(e.tagName=="VIDEO"){e.autoplay=e.loop=e.muted=e.playsInline=e.controls=true}
$("m").replaceChildren(e);$("t").textContent=d.what;$("s").textContent=`${i+1} of ${D.length} · ${d.time}`}
function pick(v){if(c.length>=D.length)return;if(!t0)localStorage.krt=t0=Date.now();c.push(v);if(c.length==D.length)localStorage.kre=Date.now();show()}
function undo(){c.pop();show()}
function done(){const g=v=>D.filter((_,i)=>c[i]==v).map(d=>d.n).join(" "),m=((localStorage.kre-t0)/60000).toFixed(1);$("b").style.display="none";$("s").textContent="";
$("t").textContent="Done. Copy this and paste it in our chat.";const a=document.createElement("textarea");a.readOnly=true;a.value=`Keep: ${g(1)}\\nSkip: ${g(0)}\\nMinutes: ${m}`;$("m").replaceChildren(a);a.select()}
$("k").onclick=()=>pick(1);$("x").onclick=()=>pick(0);$("u").onclick=undo;onkeydown=e=>{if(e.key=="ArrowRight")pick(1);if(e.key=="ArrowLeft")pick(0);if(e.key=="z")undo()};show()</script>"""
(out / "index.html").write_text(html.replace("__DATA__", json.dumps(data).replace("</", "<\\/")), encoding="utf-8")
print(len(data), "moments,", round(sum(m["out_s"] - m["in_s"] for m in ms)), "s in total")
