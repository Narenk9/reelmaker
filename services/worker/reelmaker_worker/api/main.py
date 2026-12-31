"""worker-api application."""

from fastapi import FastAPI

app = FastAPI(title="reelmaker worker-api")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
