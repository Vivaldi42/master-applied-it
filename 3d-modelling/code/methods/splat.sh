#!/usr/bin/env bash
# Gaussian splatting (Nerfstudio Splatfacto) from a COLMAP sparse model.
#
# Usage:   code/methods/splat.sh <room> <colmap-run-dir> [iterations]
# Example: code/methods/splat.sh room002 runs/exp054-room002-colmap-sparse
#          DOWNSCALE=1 GPU=1 code/methods/splat.sh room001 runs/exp097-room001-colmap-sparse 30000
#
# Settings (environment variables, defaults in brackets):
#   DOWNSCALE  training resolution: 2 = half, 1 = full [2]
#   GPU        GPU index [0]
#   iterations (3rd argument) [10000]. Gaussians stop splitting at half of the iterations
#              (5000 for 10000, 15000 for 30000 as in the Splatfacto default).
#
# Uses the main model of the COLMAP run (most registered frames) and the frames listed in its inputs.txt.
# The splat uses the camera poses of the COLMAP model, so it shares the coordinate frame
# of the marked assets. Nerfstudio re-centres and rescales the scene. This change is stored in
# outputs/.../dataparser_transforms.json.
#
# Output: runs/exp<NNN>-<room>-splat/ with the next free run number:
#   data/images/, data/sparse/   undistorted frames and camera model (COLMAP image_undistorter)
#   data/images_2/               the same frames at half resolution, used for training (DOWNSCALE=2)
#   outputs/<room>/splatfacto/run/   config.yml, dataparser_transforms.json, checkpoint
#   export/splat.ply             Gaussian splat for a splat viewer
#   timing.csv, inputs.txt, *.log
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
ROOM="$1"
COLMAP_RUN="$(realpath "$2")"
ITERATIONS="${3:-10000}"
DOWNSCALE="${DOWNSCALE:-2}"
STOP_SPLIT=$((ITERATIONS / 2))
FRAMES="$(sed -n 's/^frames: //p' "$COLMAP_RUN/inputs.txt")"
# Main model = most registered frames. Runs before sparse/main existed are handled the same way.
MODEL=$(for d in "$COLMAP_RUN"/sparse/[0-9]*-txt; do
  echo "$(grep -c '\.jpg$' "$d/images.txt") $(basename "$d" -txt)"
done | sort -n | tail -1 | cut -d' ' -f2)
COLMAP_IMAGE="colmap/colmap:latest"
NS_IMAGE="ghcr.io/nerfstudio-project/nerfstudio:1.1.5"
GPU="${GPU:-0}"

LAST=$(ls "$ROOT/runs" | sed -n 's/^exp\([0-9]\{3\}\).*/\1/p' | sort -n | tail -1)
RUN="$ROOT/runs/exp$(printf '%03d' $((10#${LAST:-0} + 1)))-$ROOM-splat"
mkdir -p "$RUN/cache"
echo "Run: $RUN"

{
  echo "room: $ROOM"
  echo "colmap run: $COLMAP_RUN (model sparse/$MODEL)"
  echo "frames: $FRAMES"
  echo "iterations: $ITERATIONS (stop split at $STOP_SPLIT)"
  echo "downscale: $DOWNSCALE"
  echo "colmap image: $(docker image inspect "$COLMAP_IMAGE" --format '{{index .RepoDigests 0}}')"
  echo "nerfstudio image: $(docker image inspect "$NS_IMAGE" --format '{{index .RepoDigests 0}}')"
  echo "git commit: $(git -C "$ROOT" rev-parse --short HEAD)"
} > "$RUN/inputs.txt"

echo "step,seconds" > "$RUN/timing.csv"
timed() {  # timed <name> <command...>: run, log to <name>.log, add duration to timing.csv
  local name="$1"; shift
  echo "=== $name"
  local t=$SECONDS
  "$@" 2>&1 | tee "$RUN/$name.log"
  echo "$name,$((SECONDS - t))" >> "$RUN/timing.csv"
}

colmap() {
  docker run --rm --gpus "device=$GPU" -u "$(id -u):$(id -g)" \
    -v "$RUN":/work -v "$COLMAP_RUN":/colmap:ro -v "$FRAMES":/frames:ro "$COLMAP_IMAGE" colmap "$@"
}

ns() {  # run a Nerfstudio command; caches inside the run folder
  docker run --rm --gpus "device=$GPU" -u "$(id -u):$(id -g)" --shm-size 2g \
    -e USER="$USER" -e XDG_CACHE_HOME=/work/cache -e MPLCONFIGDIR=/work/cache/matplotlib \
    -e TORCH_HOME=/work/cache/torch -e TORCH_EXTENSIONS_DIR=/work/cache/extensions \
    -v "$RUN":/work -w /work "$NS_IMAGE" "$@"
}

# 1. Remove lens distortion: Splatfacto expects a pinhole camera
timed undistortion colmap image_undistorter \
  --image_path /frames --input_path /colmap/sparse/$MODEL --output_path /work/data

# 2. Half-resolution copies (960 x 540 px) to shorten training (DOWNSCALE=2 only)
half_res() {
  mkdir "$RUN/data/images_2"
  for f in "$RUN"/data/images/*.jpg; do
    ffmpeg -loglevel error -i "$f" -vf "scale=iw/2:ih/2" -q:v 2 "$RUN/data/images_2/$(basename "$f")"
  done
  echo "$(ls "$RUN/data/images_2" | wc -l) images"
}
if [ "$DOWNSCALE" = 2 ]; then timed half_resolution half_res; fi

# 3. Training. Settings as in the earlier student-base preview (colmap-experiments on the Desktop).
#    --vis tensorboard: no interactive viewer, so the command ends after training.
timed training ns ns-train splatfacto \
  --data /work/data --output-dir /work/outputs \
  --experiment-name "$ROOM" --timestamp run \
  --max-num-iterations "$ITERATIONS" --steps-per-save 2000 \
  --pipeline.datamanager.cache-images cpu \
  --pipeline.model.resolution-schedule 1000 --pipeline.model.stop-split-at "$STOP_SPLIT" \
  --vis tensorboard \
  colmap --colmap-path sparse --downscale-factor "$DOWNSCALE" --eval-mode all

# 4. Export the trained Gaussians as a .ply file
timed export ns ns-export gaussian-splat \
  --load-config "/work/outputs/$ROOM/splatfacto/run/config.yml" --output-dir /work/export

echo "total,$SECONDS" >> "$RUN/timing.csv"
ls -la "$RUN/export"
