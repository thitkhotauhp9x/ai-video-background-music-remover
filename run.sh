#!/usr/bin/env bash
set -Eeuo pipefail

IMAGE="${AVBMR_IMAGE:-manhdtk59/ai-video-background-music-remover:0.2.0}"

usage() {
  echo "Usage: $0 /path/to/video [--name output_name] [--overwrite]" >&2
}

if [[ $# -lt 1 ]]; then
  usage
  exit 2
fi

VIDEO="$1"
shift
if [[ ! -f "$VIDEO" ]]; then
  echo "ERROR: Video file not found: $VIDEO" >&2
  exit 2
fi
if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: Docker is not installed." >&2
  exit 127
fi
if ! docker info >/dev/null 2>&1; then
  echo "ERROR: Docker Desktop is not running." >&2
  exit 1
fi

VIDEO_ABS="$(cd -- "$(dirname -- "$VIDEO")" && pwd -P)/$(basename -- "$VIDEO")"
VIDEO_DIR="$(dirname -- "$VIDEO_ABS")"
VIDEO_NAME="$(basename -- "$VIDEO_ABS")"

docker volume create avbmr-demucs-cache >/dev/null
if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  docker pull "$IMAGE"
fi

docker run --rm \
  --mount "type=bind,src=$VIDEO_DIR,dst=/workspace" \
  --mount "type=volume,src=avbmr-demucs-cache,dst=/root/.cache/torch" \
  -w /workspace \
  "$IMAGE" "/workspace/$VIDEO_NAME" "$@"
