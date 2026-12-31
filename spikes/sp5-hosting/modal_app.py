import json, time
import modal
app = modal.App("reelmaker-sp5")
image = modal.Image.from_dockerfile("Dockerfile", context_dir=".")
# 4 physical cores = 8 vCPU, the same as the Cloud Run test. Hard limits keep the cost down.
@app.function(image=image, cpu=(4.0, 4.0), memory=(8192, 8192), timeout=400, max_containers=1, scaledown_window=20, retries=0)
def work(kind):
    import sys; sys.path.insert(0, "/app")
    import bench
    return bench.run(kind)
@app.local_entrypoint()
def main(plan: str = "preview"):
    for step in plan.split(","):
        if step.startswith("wait"): time.sleep(int(step[4:])); continue
        t = time.time(); r = work.remote(step); r["wall_s"] = round(time.time() - t, 2)
        print("RESULT", json.dumps({"host": "modal", **r}), flush=True)
