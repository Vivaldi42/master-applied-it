#!/usr/bin/env bash
# COLMAP sparse reconstruction: camera pose per frame and sparse 3D points. No dense step.
#
# Usage:  code/methods/colmap_sparse.sh <room> <frames-dir> [every] [matcher] [mapper]
#   every    use every n-th frame (default 1: all frames)
#   matcher  sequential (default): each frame with the next 20 frames
#            exhaustive: all frame pairs, also frames far apart in time (slow for many frames)
#   mapper   incremental (default): adds one frame at a time (COLMAP mapper)
#            global: all camera poses at once (GLOMAP, COLMAP global_mapper), usually faster
# Example: code/methods/colmap_sparse.sh room002 runs/exp017-room002-sam3/frames 4 exhaustive
#
# The frames of an earlier detection run are reused and keep their names, so frame N here
# is frame N in its detections.csv. With every = 1 they are mounted read-only and not copied.
#
# Output: runs/exp<NNN>-<room>-colmap-sparse/ with the next free run number:
#   database.db     features and matches
#   sparse/<k>/     model k (binary), sparse/<k>-txt/ the same model as text files
#   sparse/main, sparse/main-txt   links to the model with the most registered frames.
#                   COLMAP does not always number the main model 0 (room003: model 1).
#   models.txt      statistics of each model (registered frames, points, reprojection error)
#   timing.csv      step,seconds
#   inputs.txt      room, frames folder, number of frames, COLMAP image digest, git commit
#   *.log           output of each COLMAP step
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
ROOM="$1"
FRAMES="$(realpath "$2")"
EVERY="${3:-1}"
MATCHER="${4:-sequential}"
MAPPER="${5:-incremental}"
IMAGE="colmap/colmap:latest"
GPU=0

# Next free run number. Numbers are never reused.
LAST=$(ls "$ROOT/runs" | sed -n 's/^exp\([0-9]\{3\}\).*/\1/p' | sort -n | tail -1)
RUN="$ROOT/runs/exp$(printf '%03d' $((10#${LAST:-0} + 1)))-$ROOM-colmap-sparse"
mkdir "$RUN" "$RUN/sparse"
echo "Run: $RUN"

# Every n-th frame: copy the selected frames into the run folder
if [ "$EVERY" -gt 1 ]; then
  mkdir "$RUN/frames"
  ls "$FRAMES" | sort | awk -v n="$EVERY" '(NR - 1) % n == 0' | xargs -I{} cp "$FRAMES/{}" "$RUN/frames/"
  FRAMES="$RUN/frames"
fi

{
  echo "room: $ROOM"
  echo "frames: $FRAMES"
  echo "every n-th frame: $EVERY"
  echo "number of frames used: $(ls "$FRAMES" | wc -l)"
  echo "matcher: $MATCHER"
  echo "mapper: $MAPPER"
  echo "colmap image: $(docker image inspect "$IMAGE" --format '{{index .RepoDigests 0}}')"
  echo "git commit: $(git -C "$ROOT" rev-parse --short HEAD)"
} > "$RUN/inputs.txt"

# Run one COLMAP command in Docker. The run folder is /work, the frames are /frames.
colmap() {
  docker run --rm --gpus "device=$GPU" -u "$(id -u):$(id -g)" \
    -v "$RUN":/work -v "$FRAMES":/frames:ro "$IMAGE" colmap "$@"
}

# Run one step, copy its output to <name>.log and add its duration to timing.csv
echo "step,seconds" > "$RUN/timing.csv"
step() {
  local name="$1"; shift
  echo "=== $name"
  local t=$SECONDS
  colmap "$@" 2>&1 | tee "$RUN/$name.log"
  echo "$name,$((SECONDS - t))" >> "$RUN/timing.csv"
}

# 1. SIFT keypoints per frame. One camera with fixed zoom, so one set of intrinsics.
step feature_extraction feature_extractor \
  --database_path /work/database.db --image_path /frames \
  --ImageReader.single_camera 1

# 2. Matching. Sequential: each frame with the next 20 frames (fast, but two views of the
#    same object far apart in time are never compared). Exhaustive: all pairs.
if [ "$MATCHER" = exhaustive ]; then
  step matching exhaustive_matcher --database_path /work/database.db
else
  step matching sequential_matcher --database_path /work/database.db \
    --SequentialMatching.overlap 20
fi

# 3. Camera poses and sparse points. COLMAP may split the frames into several models.
if [ "$MAPPER" = global ]; then
  step mapping global_mapper \
    --database_path /work/database.db --image_path /frames --output_path /work/sparse
else
  step mapping mapper \
    --database_path /work/database.db --image_path /frames --output_path /work/sparse
fi

# 4. Statistics and a text copy of every model (text is easy to read from Python)
for model in "$RUN"/sparse/*/; do
  k=$(basename "$model")
  { echo "=== model $k"; colmap model_analyzer --path "/work/sparse/$k" 2>&1; } >> "$RUN/models.txt"
  mkdir "$RUN/sparse/$k-txt"
  colmap model_converter --input_path "/work/sparse/$k" \
    --output_path "/work/sparse/$k-txt" --output_type TXT
done

# 5. Main model = most registered frames (header lines in images.txt end with the frame name)
MAIN=$(for d in "$RUN"/sparse/*-txt; do
  echo "$(grep -c '\.jpg$' "$d/images.txt") $(basename "$d" -txt)"
done | sort -n | tail -1 | cut -d' ' -f2)
ln -s "$MAIN" "$RUN/sparse/main"
ln -s "$MAIN-txt" "$RUN/sparse/main-txt"
echo "main model: $MAIN" | tee -a "$RUN/inputs.txt"

echo "total,$SECONDS" >> "$RUN/timing.csv"
grep -E "=== model|Registered images|Points:|Mean reprojection" "$RUN/models.txt"
