FROM python:3.12-slim-trixie
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
COPY make_clips.sh /app/
RUN bash /app/make_clips.sh
COPY bench.py server.py /app/
WORKDIR /app
CMD ["python", "server.py"]
