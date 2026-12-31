#!/usr/bin/env bash
# Run a command in the spike container. Media is read-only; results go to media/work.
export PATH="$LOCALAPPDATA/Programs/DockerDesktop/resources/bin:$PATH" MSYS_NO_PATHCONV=1
R="$(cygpath -m "$(cd "$(dirname "$0")/../.." && pwd)")"; M="$(cygpath -m "$HOME/reelmaker-media")"
exec docker run --rm --cpus "${CPUS:-4}" --network "${NET:-none}" -v "$R:/work:ro" -v "$M:/media:ro" \
  -v "$M/work:/out" -v "$M/work/models:/models:ro" -v "$M/work/cache:/root/.cache" ${GEMINI_API_KEY:+-e GEMINI_API_KEY} -e PYTHONDONTWRITEBYTECODE=1 reelmaker-spikes "$@"
