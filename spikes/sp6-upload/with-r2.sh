#!/bin/bash
# Run docker with only the R2 settings from .env.local. Values are never printed.
export PATH="$LOCALAPPDATA/Programs/DockerDesktop/resources/bin:$PATH" MSYS_NO_PATHCONV=1
root="$(cd "$(dirname "$0")/../.." && pwd)"; flags=()
for k in R2_ACCOUNT_ID R2_ACCESS_KEY_ID R2_SECRET_ACCESS_KEY R2_BUCKET; do
  v="$(sed -nE "s/^$k[[:space:]]*=[[:space:]]*//p" "$root/.env.local" | tail -1 | tr -d "\r\"'" | sed 's/[[:space:]]*$//')"
  [ -n "$v" ] || { echo "$k is empty"; exit 1; }; export "$k=$v"; flags+=(-e "$k"); done
exec docker run "${flags[@]}" -v "$(cygpath -m "$root/spikes/sp6-upload"):/w" -w /w "$@"
