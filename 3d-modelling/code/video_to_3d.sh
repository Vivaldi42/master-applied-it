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
#   PYTHON    Python with numpy and scipy [python3]
#
# Steps and run folders (each step gets its own run folder with the next free number):
#   1. detection    code/run_pipeline.py              exp<NNN>-<room>-<detector>   (skipped with detection-run)
#   2. poses        code/methods/colmap_sparse.sh     exp<NNN>-<room>-colmap-sparse
#   3. marking      code/methods/mark_asset.py        exp<NNN>-<room>-mark
#   4. splat        code/methods/splat.sh             exp<NNN>-<room>-splat
#   5. markers      code/methods/splat_markers.py     exp<NNN>-<room>-splat-marked
#   6. viewer       code/viewer/make_viewer.py        exp<NNN>-<room>-viewer
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
ROOM="$1"
DET="${2:-}"
ASSET="${ASSET:-fire extinguisher}"
DETECTOR="${DETECTOR:-sam3}"
EVERY="${EVERY:-4}"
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
if [ -z "$DET" ]; then
  ASSETS_FILE=$(mktemp)
  printf 'asset\n%s\n' "$ASSET" > "$ASSETS_FILE"
  "$PYTHON" code/run_pipeline.py "$DETECTOR" "$ROOM" --assets "$ASSETS_FILE"
  rm "$ASSETS_FILE"
  DET=$(newest "$DETECTOR")
fi
DETECTIONS="$DET/detect/${ASSET// /_}/detections.csv"
[ -f "$DETECTIONS" ] || { echo "Error: $DETECTIONS not found" >&2; exit 1; }
echo "detections: $DETECTIONS"

echo "##### 2. Camera poses (COLMAP)"
code/methods/colmap_sparse.sh "$ROOM" "$DET/frames" "$EVERY" exhaustive
COLMAP=$(newest colmap-sparse)

echo "##### 3. Marking and counting"
MARK=$(next_run mark)
"$PYTHON" code/methods/mark_asset.py "$COLMAP/sparse/main-txt" "$DETECTIONS" "$MARK"

echo "##### 4. Gaussian splat"
code/methods/splat.sh "$ROOM" "$COLMAP"
SPLAT=$(newest splat)

echo "##### 5. Markers in the splat"
MARKED=$(next_run splat-marked)
"$PYTHON" code/methods/splat_markers.py "$SPLAT" "$MARK/assets.csv" "$MARKED"

echo "##### 6. Viewer"
VIEWER=$(next_run viewer)
"$PYTHON" code/viewer/make_viewer.py "$COLMAP" "$SPLAT" "$MARK" "$MARKED" "$DETECTIONS" "$VIEWER"
{
  echo "detection: $DET"
  echo "colmap: $COLMAP"
  echo "mark: $MARK"
  echo "splat: $SPLAT"
  echo "splat-marked: $MARKED"
  echo "total seconds (without reused detection): $((SECONDS - START))"
} > "$VIEWER/runs.txt"

echo
echo "Done in $(((SECONDS - START) / 60)) min. Assets: $(($(wc -l < "$MARK/assets.csv") - 1))"
echo "Start the viewer:"
echo "  python3 -m http.server 8000 --bind 127.0.0.1 --directory $VIEWER"
echo "Then forward port 8000 in the VS Code Ports panel and open http://localhost:8000"
