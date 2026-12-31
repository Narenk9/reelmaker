FROM python:3.12-slim-trixie
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libheif-examples curl git && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy scipy opencv-python-headless pillow pillow-heif soundfile
RUN pip install --no-cache-dir torch torchaudio --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir einops rotary-embedding-torch soxr https://github.com/CPJKU/beat_this/archive/main.zip
WORKDIR /work
