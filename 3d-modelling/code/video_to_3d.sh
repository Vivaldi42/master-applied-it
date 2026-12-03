#!/usr/bin/env bash
# One command: video -> 3D model (Gaussian splat) with the detected assets marked -> browser viewer.
#
# Usage:   code/video_to_3d.sh <room> [detection-run]
# Example: code/video_to_3d.sh room002
#          code/video_to_3d.sh room002 runs/exp017-room002-sam3     (reuse an earlier detection run)
#
# Settings (environment variables, defaults in brackets):
#   ASSET     asset type to detect and mark ["fire extinguisher"]
#   DETECTOR  sam3 or yoloe [sam3]
#   EVERY     COLMAP uses every n-th frame [4]
#   MAPPER    COLMAP mapper: incremental or global (GLOMAP) [incremental]
#   PYTHON    Python with numpy and scipy [python3]
#
# Steps and run folders (each step gets its own run folder with the next free number):
#   1. detection    code/run_pipeline.py              exp<NNN>-<room>-<detector>   (skipped with detection-run)
#   2. poses        code/methods/colmap_sparse.sh     exp<NNN>-<room>-colmap-sparse
#   3. splat        code/methods/splat.sh             exp<NNN>-<room>-splat
#   4. marking      code/methods/mark_asset.py        exp<NNN>-<room>-mark
#   5. viewer       code/viewer/make_viewer.py        exp<NNN>-<room>-viewer   (numbered dot per asset)
#
# Detection runs in the background on GPU 1. Poses and splat run at the same time on GPU 0.
# They need only the frames, which the detection run extracts first. Marking waits for both.
# The output of the detection is in <detection-run>/run.log.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
ROOM="$1"
DET="${2:-}"
ASSET="${ASSET:-fire extinguisher}"
DETECTOR="${DETECTOR:-sam3}"
EVERY="${EVERY:-4}"
MAPPER="${MAPPER:-incremental}"
PYTHON="${PYTHON:-python3}"
START=$SECONDS

next_run() {  # next_run <suffix>: path of the next free run folder (not created)
  local last
  last=$(ls runs | sed -n 's/^exp\([0-9]\{3\}\).*/\1/p' | sort -n | tail -1)
  echo "runs/exp$(printf '%03d' $((10#${last:-0} + 1)))-$ROOM-$1"
}
newest() {  # newest <suffix>: the most recent run folder with this suffix
  ls -d runs/exp*-"$ROOM-$1" | sort | tail -1
}

echo "##### 1. Detection: $ASSET"
DET_PID=""
PARALLEL=no
[ -n "$DET" ] && echo "reused: $DET"
if [ -z "$DET" ]; then
  echo "runs in the background on GPU 1"
  PARALLEL=yes
  ASSETS_FILE=$(mktemp)
  DET_OUT=$(mktemp)
  printf 'asset\n%s\n' "$ASSET" > "$ASSETS_FILE"
  DET=$(next_run "$DETECTOR")   # run_pipeline.py uses the same numbering rule
  GPUS=1 "$PYTHON" code/run_pipeline.py "$DETECTOR" "$ROOM" --assets "$ASSETS_FILE" > "$DET_OUT" 2>&1 &
  DET_PID=$!
  trap '[ -n "$DET_PID" ] && kill "$DET_PID" 2>/dev/null; true' EXIT   # stop the detection if this script fails
  # Wait until the frames are extracted: run_pipeline.py starts the method after the frames
  until grep -qs "=== 2. Method" "$DET/run.log"; do
    if ! kill -0 "$DET_PID" 2>/dev/null && ! grep -qs "=== 2. Method" "$DET/run.log"; then
      echo "Error: detection stopped before the frames were extracted" >&2; cat "$DET_OUT" >&2; exit 1
    fi
    sleep 2
  done
  echo "frames: $DET/frames ($(ls "$DET/frames" | wc -l)), detection continues in the background"
fi

echo "##### 2. Camera poses (COLMAP, GPU 0)"
code/methods/colmap_sparse.sh "$ROOM" "$DET/frames" "$EVERY" exhaustive "$MAPPER"
COLMAP=$(newest colmap-sparse)

echo "##### 3. Gaussian splat (GPU 0)"
code/methods/splat.sh "$ROOM" "$COLMAP"
SPLAT=$(newest splat)

if [ -n "$DET_PID" ]; then
  echo "##### Waiting for the detection"
  if ! wait "$DET_PID"; then
    DET_PID=""
    echo "Error: detection failed, see $DET/run.log" >&2; tail -20 "$DET_OUT" >&2; exit 1
  fi
  DET_PID=""
  rm "$ASSETS_FILE" "$DET_OUT"
fi
DETECTIONS="$DET/detect/${ASSET// /_}/detections.csv"
[ -f "$DETECTIONS" ] || { echo "Error: $DETECTIONS not found" >&2; exit 1; }
echo "detections: $DETECTIONS"

echo "##### 4. Marking and counting"
MARK=$(next_run mark)
"$PYTHON" code/methods/mark_asset.py "$COLMAP/sparse/main-txt" "$DETECTIONS" "$MARK"

echo "##### 5. Viewer"
VIEWER=$(next_run viewer)
"$PYTHON" code/viewer/make_viewer.py "$COLMAP" "$SPLAT" "$MARK" "$DETECTIONS" "$VIEWER"
{
  echo "detection: $DET"
  echo "colmap: $COLMAP"
  echo "mark: $MARK"
  echo "splat: $SPLAT"
  echo "detection in parallel with COLMAP and splat: $PARALLEL"
  echo "total seconds (without reused detection): $((SECONDS - START))"
} > "$VIEWER/runs.txt"

echo
echo "Done in $(((SECONDS - START) / 60)) min. Assets: $(($(wc -l < "$MARK/assets.csv") - 1))"
echo "Start the viewer:"
echo "  python3 -m http.server 8000 --bind 127.0.0.1 --directory $VIEWER"
echo "Then forward port 8000 in the VS Code Ports panel and open http://localhost:8000"
echo "(port in use: take 8001 and forward 8001)"
