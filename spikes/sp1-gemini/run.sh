#!/usr/bin/env bash
# Pass only the Gemini key to the container, without printing it.
cd "$(dirname "$0")/../.."
export GEMINI_API_KEY="$(sed -nE 's/^[[:space:]]*GEMINI_API_KEY[[:space:]]*=[[:space:]]*//p' .env.local | tail -1 | tr -d "\"'\r" | xargs)"
NET=bridge CPUS=1 exec spikes/common/run.sh python "$@"
