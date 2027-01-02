# One image for worker-api and worker-batch.
FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv

FROM python:3.12-slim-trixie@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76 AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app

# The beat model (MIT, https://github.com/CPJKU/beat_this). The checksum pins the exact file.
FROM scratch AS model
ADD --chmod=644 --checksum=sha256:8c328b45f59d8dd3dff219253ff6a8d6482be57d0133a29140e2febbf8eb8331 https://cloud.cp.jku.at/public.php/dav/files/7ik4RrBKTS273gp/final0.ckpt /beat_this-final0.ckpt

# Finds faces (MIT, https://github.com/opencv/opencv_zoo). SP3 and SP4 tested this exact file.
FROM scratch AS face-model
ADD --chmod=644 --checksum=sha256:8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4 https://huggingface.co/opencv/face_detection_yunet/resolve/3cc26e7f1014a5ee5d74a42acee58bafc9d0a310/face_detection_yunet_2023mar.onnx /yunet-2023mar.onnx

FROM base AS deps
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev --no-install-project

# `docker build --target check` runs every worker check without a local Python.
FROM deps AS check
# pyright runs on Node, which needs libatomic.
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 && rm -rf /var/lib/apt/lists/*
RUN uv sync --locked --no-install-project
COPY --from=model / /models/
COPY --from=face-model / /models/
COPY . .
RUN uv sync --locked \
 && uv run ruff check . && uv run ruff format --check . \
 && uv run pyright && uv run pytest

FROM base AS runtime
RUN useradd --create-home --uid 10001 worker
COPY --from=deps /app/.venv ./.venv
COPY --from=model / /models/
COPY --from=face-model / /models/
COPY reelmaker_worker ./reelmaker_worker
ENV PATH="/app/.venv/bin:$PATH"
USER worker
# The worker user must be able to read the models.
RUN test -r /models/beat_this-final0.ckpt && test -r /models/yunet-2023mar.onnx
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s CMD ["python", "-c", "import urllib.request as r; r.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
CMD ["uvicorn", "reelmaker_worker.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
