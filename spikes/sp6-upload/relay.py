"""Throwaway: serve the test page from Modal and pass its requests to the signing server on the laptop.
The storage key stays on the laptop. Everything stops when this script stops."""
import os, queue, time, urllib.request, urllib.error, uuid
from concurrent.futures import ThreadPoolExecutor
import modal
T = os.environ.get("RELAY_TOKEN") or uuid.uuid4().hex
app = modal.App("reelmaker-sp6", image=modal.Image.debian_slim().pip_install("fastapi").add_local_dir("src", "/src"))
todo = modal.Queue.from_name("sp6-todo", create_if_missing=True)
done = modal.Dict.from_name("sp6-done", create_if_missing=True)

@app.function(cpu=0.25, memory=256, max_containers=1, min_containers=1, timeout=300, secrets=[modal.Secret.from_dict({"RELAY_TOKEN": T})])
@modal.concurrent(max_inputs=100)
@modal.asgi_app()
def web():
    import asyncio
    from fastapi import FastAPI, Request, Response
    from fastapi.responses import FileResponse
    api, t = FastAPI(docs_url=None, redoc_url=None, openapi_url=None), os.environ["RELAY_TOKEN"]
    @api.get("/{a}/")
    async def page(a: str): return FileResponse("/src/index.html", headers={"cache-control": "no-store"}) if a == t else Response(status_code=404)
    @api.get("/{a}/app.js")
    async def js(a: str): return FileResponse("/src/app.js", headers={"cache-control": "no-store"}) if a == t else Response(status_code=404)
    @api.post("/{a}/{p}")
    async def pas(a: str, p: str, r: Request):
        b = await r.body()
        if a != t or p not in ("log", "sign", "verify") or len(b) > 200_000: return Response(status_code=404)
        i = uuid.uuid4().hex; await todo.put.aio([i, p, b.decode()])
        if p == "log": return {}
        for _ in range(150):
            x = await done.pop.aio(i, None)
            if x: return Response(x[1], status_code=x[0], media_type="application/json")
            await asyncio.sleep(0.15)
        return Response("{}", status_code=504)
    return api

def handle(m):
    i, p, b = m
    try: c, o = 200, urllib.request.urlopen(f"http://127.0.0.1:8787{open('.url').read().strip()}{p}", b.encode(), timeout=20).read().decode()
    except Exception as e: c, o = getattr(e, "code", 502), "{}"
    if p != "log": done[i] = (c, o)

@app.local_entrypoint()
def main():
    todo.clear(); print("LINK", f"{web.get_web_url()}/{T}/", flush=True); end = time.time() + 3 * 3600
    with ThreadPoolExecutor(12) as ex:
        while time.time() < end:
            try: [ex.submit(handle, m) for m in todo.get_many(50, timeout=10)]
            except queue.Empty: pass
            except Exception as e: print("relay", type(e).__name__, flush=True); time.sleep(2)
